"""In-process coding and automation-review tools replacing ``opencode run`` CLI shellouts.

When ``RON_OPENCODE_SERVER_URL`` is configured, ``build_software`` may call OpenCode Server's HTTP
API directly through the process-shared ``httpx.AsyncClient`` pool; otherwise it executes a bounded
``create_harness`` agent directly in-process over the session's build workspace (or Squad's
``workspace_dir``). Never shells out to ``opencode run`` or ``computer_start_process``.
"""

from __future__ import annotations

import asyncio
import logging
import re
from contextlib import suppress
from pathlib import Path
from typing import Any, Literal

from strands import tool
from strands.types.tools import AgentTool, ToolContext
from strands.vended_plugins.todos import Todos
from strands_harness import create_harness

from agent.api.core import config as app_config
from agent.api.core.build_workspace import ensure_workspace
from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.retry_policy import RunBudgetHook, TransientModelRetryStrategy

logger = logging.getLogger(__name__)

_SLUG_RE = re.compile(r"[^a-z0-9-]+")
REVIEW_MAX_TURNS = 15
BUILD_MAX_TURNS = 40
BUILD_TIMEOUT_S = 1800.0


def _slugify(name: str) -> str:
    slug = _SLUG_RE.sub("-", (name or "").strip().lower()).strip("-")
    return (slug[:48] or "app")


def _extract_text(result: Any) -> str:
    message = getattr(result, "message", None)
    if not isinstance(message, dict):
        return str(result) if result is not None else ""
    parts = [
        str(block["text"])
        for block in (message.get("content") or [])
        if isinstance(block, dict) and isinstance(block.get("text"), str)
    ]
    return "\n".join(parts).strip()


def _resolve_model() -> Any:
    from agent.api.core.panel_agent import build_model, default_selection

    selection = default_selection()
    if selection is None:
        raise RuntimeError("No AI model provider is configured for coding_agent")
    return build_model(selection[0], selection[1], hosted_tools=False)


async def _run_opencode_http(
    *,
    project_name: str,
    kind: Literal["web", "android", "tool"],
    brief: str,
    workdir: Path,
) -> dict[str, Any]:
    """Optional direct OpenCode Server HTTP API call using the shared ``httpx.AsyncClient`` pool."""
    from agent.api.core.provider_clients import shared_http_client

    base = app_config.RON_OPENCODE_SERVER_URL.rstrip("/")
    client = shared_http_client()
    auth = ("opencode", app_config.RON_OPENCODE_SERVER_PASSWORD) if app_config.RON_OPENCODE_SERVER_PASSWORD else None
    created = await client.post(
        f"{base}/session",
        json={"title": f"{kind}: {project_name}", "directory": str(workdir)},
        auth=auth,
    )
    created.raise_for_status()
    session_data = created.json()
    session_id = session_data.get("id")
    if not session_id:
        raise RuntimeError("OpenCode server did not return a session id")
    prompt = (
        f"Build a {kind} project named `{project_name}` in `{workdir}`.\n\n"
        f"{brief.strip()}"
    )
    sent = await client.post(
        f"{base}/session/{session_id}/message",
        json={"parts": [{"type": "text", "text": prompt}]},
        auth=auth,
    )
    sent.raise_for_status()
    payload = sent.json()
    return {
        "status": "completed",
        "backend": "opencode_http",
        "session_id": session_id,
        "project_name": project_name,
        "kind": kind,
        "workspace_dir": str(workdir),
        "response": payload,
    }


async def _run_review_automation(brief: str, cancel_signal: Any) -> dict[str, Any]:
    model = await asyncio.to_thread(_resolve_model)
    budget = RunBudgetHook(max_turns=REVIEW_MAX_TURNS, run_timeout=300.0)
    reviewer = await asyncio.to_thread(
        create_harness,
        name="Automation Reviewer",
        model=model,
        instructions=(
            "You are a concise, read-only software & automation architect. Review the supplied brief and advise: "
            "(1) what parts can be automated today and how, (2) whether a web or Android app is worth building "
            "(do NOT build anything), (3) what specialist agent could run on a schedule, and (4) what multi-step "
            "effort should become a Project with starter issues."
        ),
        builtin_tools={"*": False, "read": True},
        builtin_plugins=[],
        plugins=ensure_pacific_clock(),
        hooks=[budget],
        retry_strategy=TransientModelRetryStrategy(),
        session=False,
        memory=False,
        caching=False,
        callback_handler=None,
        load_tools_from_directory=False,
    )
    try:
        result = await reviewer.invoke_async(brief, cancel_signal=cancel_signal)
        return {"status": "completed", "review": _extract_text(result)}
    finally:
        if getattr(reviewer, "memory_manager", None) is not None:
            with suppress(Exception):
                await reviewer.memory_manager.flush()
        with suppress(Exception):
            await asyncio.to_thread(reviewer.cleanup)


async def _run_build_software(
    *,
    user_id: str,
    project_name: str,
    kind: Literal["web", "android", "tool"],
    brief: str,
    workspace_dir: str | None,
    default_workspace: Path | None,
    cancel_signal: Any,
) -> dict[str, Any]:
    slug = _slugify(project_name)
    if workspace_dir:
        workdir = Path(workspace_dir).expanduser().resolve()
        workdir.mkdir(parents=True, exist_ok=True)
    elif default_workspace is not None:
        workdir = default_workspace.resolve()
        workdir.mkdir(parents=True, exist_ok=True)
    else:
        workdir = ensure_workspace(user_id, f"coding-{slug}")

    if app_config.RON_OPENCODE_SERVER_URL:
        return await _run_opencode_http(project_name=slug, kind=kind, brief=brief, workdir=workdir)

    kind_guidance = {
        "web": (
            "Build a static site or Vite web app in the workspace that builds cleanly to `dist/` with "
            "`index.html` and a 512x512 `icon.png` linked as icon and apple-touch-icon."
        ),
        "android": (
            "Build a Kotlin + Jetpack Compose Android project (compileSdk/targetSdk 36, minSdk 29, "
            f"applicationId `com.ren.apps.{slug.replace('-', '')}`) and assemble its debug APK if the "
            "Android SDK/Gradle toolchain is present in this environment."
        ),
        "tool": (
            "Write a clean, self-contained Strands `@tool` Python module (no extraneous files) and verify "
            "syntax and unit tests in the workspace."
        ),
    }[kind]
    model = await asyncio.to_thread(_resolve_model)
    budget = RunBudgetHook(max_turns=BUILD_MAX_TURNS, run_timeout=BUILD_TIMEOUT_S)
    builder = await asyncio.to_thread(
        create_harness,
        name="Software Builder",
        model=model,
        instructions=(
            f"You are Ren's in-process software builder working inside `{workdir}`.\n"
            f"Project: `{slug}` (kind: `{kind}`).\n"
            f"{kind_guidance}\n"
            "Verify what you built and report exact created file paths (and any APK or dist/ output path)."
        ),
        builtin_tools={"*": False, "shell": True, "read": True, "write": True, "edit": True},
        builtin_plugins=[],
        plugins=ensure_pacific_clock([Todos()]),
        hooks=[budget],
        retry_strategy=TransientModelRetryStrategy(),
        session=False,
        memory=False,
        caching=False,
        callback_handler=None,
        load_tools_from_directory=False,
    )
    try:
        result = await builder.invoke_async(brief, cancel_signal=cancel_signal)
        return {
            "status": "completed",
            "backend": "in_process",
            "project_name": slug,
            "kind": kind,
            "workspace_dir": str(workdir),
            "summary": _extract_text(result),
        }
    finally:
        if getattr(builder, "memory_manager", None) is not None:
            with suppress(Exception):
                await builder.memory_manager.flush()
        with suppress(Exception):
            await asyncio.to_thread(builder.cleanup)


@tool(context=True)
async def review_automation(brief: str, tool_context: ToolContext = None) -> dict[str, Any]:
    """Run a read-only in-process automation & architecture review over ``brief``.

    Args:
        brief: Summary of recent journal notes, workflows, messages, and relevant people.
        tool_context: Native invocation context (forwards ``cancel_signal``).
    """
    if not brief.strip():
        raise ValueError("brief must not be empty")
    cancel_signal = getattr(tool_context, "cancel_signal", None) if tool_context is not None else None
    return await _run_review_automation(brief.strip(), cancel_signal)


@tool(context=True)
async def build_software(
    project_name: str,
    kind: Literal["web", "android", "tool"],
    brief: str,
    workspace_dir: str | None = None,
    tool_context: ToolContext = None,
) -> dict[str, Any]:
    """Build a web app, Android app, or tool module in-process (or via OpenCode Server HTTP API if configured).

    Args:
        project_name: Short project name (normalized to kebab-case).
        kind: One of ``"web"``, ``"android"``, or ``"tool"``.
        brief: Detailed specification of what to build, stack, outputs, and checks.
        workspace_dir: Optional target directory (e.g. Squad's run workspace).
        tool_context: Native invocation context (forwards ``cancel_signal``).
    """
    if not project_name.strip() or not brief.strip():
        raise ValueError("project_name and brief are required")
    cancel_signal = getattr(tool_context, "cancel_signal", None) if tool_context is not None else None
    return await _run_build_software(
        user_id="default",
        project_name=project_name,
        kind=kind,
        brief=brief,
        workspace_dir=workspace_dir,
        default_workspace=None,
        cancel_signal=cancel_signal,
    )


def coding_tools(user_id: str, *, default_workspace: Path | None = None) -> list[AgentTool]:
    """Return user/workspace-bound ``review_automation`` and ``build_software`` tools."""

    @tool(context=True)
    async def build_software(
        project_name: str,
        kind: Literal["web", "android", "tool"],
        brief: str,
        workspace_dir: str | None = None,
        tool_context: ToolContext = None,
    ) -> dict[str, Any]:
        """Build a web app, Android app, or tool module in-process (or via OpenCode Server HTTP API if configured).

        Args:
            project_name: Short project name (normalized to kebab-case).
            kind: One of ``"web"``, ``"android"``, or ``"tool"``.
            brief: Detailed specification of what to build, stack, outputs, and checks.
            workspace_dir: Optional target directory (defaults to the caller's build workspace).
            tool_context: Native invocation context (forwards ``cancel_signal``).
        """
        if not project_name.strip() or not brief.strip():
            raise ValueError("project_name and brief are required")
        cancel_signal = getattr(tool_context, "cancel_signal", None) if tool_context is not None else None
        return await _run_build_software(
            user_id=user_id,
            project_name=project_name,
            kind=kind,
            brief=brief,
            workspace_dir=workspace_dir,
            default_workspace=default_workspace,
            cancel_signal=cancel_signal,
        )

    return [review_automation, build_software]


__all__ = [
    "build_software",
    "coding_tools",
    "review_automation",
]
