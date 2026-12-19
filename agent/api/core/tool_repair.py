"""Per-user tool repair (CAT-50/51) on native SDK, harness, evals and vendored-tool surfaces.

Tenant = ``user_id``. A repaired tool is a **user-scoped revision** stored under the user's HF
namespace (``panel/users/<sha256(user_id)>/tool-repairs/<tool>/``); other users keep importing
the vendored library file. There is no global activation and no maintainer promotion path.

Pipeline (each piece is a public surface that already exists in this repo):

1. ``ToolRepairTrigger`` (``AfterToolCallEvent``, order 310) fast-paths on success and counts
   ``(tool_name, exception class)`` failures of **every** tool in one live session. At
   ``RON_TOOL_REPAIR_THRESHOLD`` identical failures it captures the evidence (tool spec, exact arguments, error, the user's
   current request, the surrounding messages, browser target) and **starts one bounded
   investigation** through :class:`RepairService` without awaiting it. Active investigations are
   deduplicated per ``(user, tool)``; cancelled calls, hook retries and the fixer's own tools never
   trigger. No approval is needed to investigate; nothing is applied without approval.
2. The fixer is one ``create_harness`` agent run in the background by ``RepairService`` (an
   asyncio task; one per ``(user, tool)``, streamed with ``Agent.stream_async``): the provider
   and model the user picked for the session where the tool failed, the harness built-ins ``shell``/``read``/``write``/``edit`` routed through the SDK
   ``Agent(sandbox=)`` seam (a per-run ``DockerSandbox`` when Docker works, otherwise the SDK local
   environment with real host paths), ``todos``/``environment``, read-only memory search and the
   application tools ``record_demonstration``/``submit_repair``. Its input is the native Agent SOP
   prompt; its stream renders as the panel's "Repair" chain; it ends with ``submit_repair``.
3. Diagnosis = ``strands_evals.detectors.diagnose_session`` over the in-memory exporter spans
   (``RON_TOOL_OBSERVATION=1``) or, without it, the ``agent.state`` outcomes — redacted by
   ``tool_observation.redact_outcome`` before anything leaves the session. The **wrapper audit**
   and the reflection checklist are SOP steps (``agent/sops/repairing-a-broken-tool.sop.md``,
   retrieved through the pinned ``strands_agents_sops`` server by ``native_sop_prompt``).
4. The panel's Approve is ``activate`` with the ``approval_token`` (bound to owner, base ``sha256``
   and artifact digest); it re-checks all of them, writes ``active.json`` and swaps the
   tool in every live session of that user via ``PanelToolCatalog.reload_tool`` (native
   ``ToolRegistry.replace``: effective at the SDK's next invocation). New sessions consult
   ``active.json`` through ``revision_resolver`` before importing a vendored file.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import re
import shutil
import socket
import subprocess
import threading
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, override

from strands import Agent, tool
from strands.session import SnapshotSessionManager
from strands.hooks import AfterToolCallEvent, BeforeToolCallEvent, HookProvider, HookRegistry
from strands.types.tools import AgentTool
from strands.vended_plugins.context_injector import ContextInjector, InjectionContext
from strands_harness import create_harness

from agent.api.core import config
from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.dreaming import MEMORY_PROTOCOL, brain_memory
from agent.api.core.failure_note import FailureNote
from agent.api.core.native_sop import native_sop_prompt
from agent.api.core.panel_storage import _user_scope, get_user_session_storage
from agent.api.core.user_steering import FIXER_NAME
from agent.api.core.tool_observation import (
    file_sha256, is_library_tool, redact_outcome, tool_outcome, tool_source,
)

logger = logging.getLogger(__name__)

#: ``agent.state`` keys.
REPAIR_COUNTS_STATE_KEY = "panel.tool_repair.counts"      # {"<tool>|<ExceptionClass>": int}
REPAIR_REQUEST_STATE_KEY = "panel.tool_repair.request"     # the latest proposal (one at a time)
REPAIR_CONTEXT_STATE_KEY = "panel.tool_repair.context"     # per-tool recorded tool_use blocks
REPAIR_NOTICES_STATE_KEY = "panel.tool_repair.notices"     # revisions already announced to this session
REPAIR_HOOK_ORDER = 310
SOP_NAME = "repairing-a-broken-tool"
SOPS_DIR = Path(__file__).resolve().parents[2] / "sops"
PROJECT_ROOT = Path(__file__).resolve().parents[3]
CORE_DIR = Path(__file__).resolve().parent
STORAGE_PREFIX = "tool-repairs"
MAX_CONTEXT_EXAMPLES = 4
MAX_CONTEXT_RECORDED = 12
#: Tools whose demonstrations must be dry runs (they change the outside world).
SIDE_EFFECT_TOOLS = frozenset({"shell", "write", "edit", "editor", "mcp_router", "http_request", "use_skill"})
#: Native evals fix types plus Ron's own classification layered on top.
FIX_TYPES = ("SYSTEM_PROMPT_FIX", "TOOL_DESCRIPTION_FIX", "OTHERS", "WRAPPER_FIX")
#: ``submit_repair`` statuses plus the lifecycle statuses the service/activation write.
REVISION_STATUSES = ("proposed", "investigating", "verified", "failed", "unverified", "not_reproducible", "needs_maintainer",
                     "blocked", "cancelled", "declined", "active", "rolled_back")
_REV = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
_TOOL = re.compile(r"^[A-Za-z0-9_]{1,80}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _host() -> str:
    """The process family a repair runs in: manifests live in shared storage, and only the host that ran a fixer
    continues it after a restart."""
    return f"{socket.gethostname()}:{config.SESSION_STORAGE_DIR}"


def _workspace(user_id: str, revision: str) -> Path:
    return config.SESSION_STORAGE_DIR / "repairs" / _user_scope(user_id).rsplit("/", 1)[-1] / revision


def fixer_a2a_tools(urls: Sequence[str] | None = None) -> list[AgentTool]:
    """Strands' native ``make_a2a_client`` tool over the fixer's **own** peers only:
    ``urls`` / ``RON_TOOL_REPAIR_A2A_AGENTS``. The panel A2A server (``/a2a``, Ron's agent with host
    shell tools) is deliberately not a fixer peer: the fixer is isolated, and a peer that executes
    host tools on its behalf would defeat that. ``[]`` when A2A is disabled or no peer is listed."""
    from strands.vended_tools import make_a2a_client
    from agent.api.core.a2a_tools import _valid, a2a_enabled

    if not a2a_enabled():
        return []
    raw = list(urls) if urls is not None else [u.strip() for u in config.RON_TOOL_REPAIR_A2A_AGENTS.split(",") if u.strip()]
    known: list[str] = []
    for url in raw:
        cleaned = url.strip().rstrip("/")
        if cleaned and _valid(cleaned) and cleaned not in known:
            known.append(cleaned)
    if not known:
        return []
    return [make_a2a_client(allowed_endpoints=known)]


@dataclass(frozen=True)
class RepairConfig:
    enabled: bool = True
    threshold: int = 2
    timeout_s: int | None = None
    a2a_agents: tuple[str, ...] | None = None     # None -> RON_TOOL_REPAIR_A2A_AGENTS (fixer-only peers)
    max_concurrent: int | None = None

    @classmethod
    def from_env(cls) -> RepairConfig:
        threshold = int(os.getenv("RON_TOOL_REPAIR_THRESHOLD", str(config.RON_TOOL_REPAIR_THRESHOLD)))
        return cls(
            enabled=os.getenv("RON_TOOL_REPAIR", "1") != "0",
            threshold=max(1, threshold),
        )


# --- Trigger ----------------------------------------------------------------------------------

def _exception_class(outcome: dict[str, Any]) -> str:
    exception = outcome.get("exception")
    if isinstance(exception, str) and exception:
        return exception.split(":", 1)[0]
    return str(outcome.get("status") or "error")


#: Where the failing tool lives. Every kind is repairable per user; the kind selects HOW
#: (``REPAIR_KINDS``): ``library`` -> a repaired copy of the vendored file (``file``); ``mcp`` ->
#: a repaired copy of the MCP server package run by this user's server process (``server``) or
#: an adapter; ``core``/``other`` -> an adapter (installed/plugin code is wrapped, not edited).
TARGET_KINDS = ("library", "mcp", "core", "other")
#: ``file``: swap the vendored module. ``adapter``: wrap the registered tool with the user's
#: ``transform_input``/``transform_result`` module (works for ANY tool, including MCP/browser).
#: ``server``: run this user's browser MCP server from a repaired copy of ``electron_playwright_mcp``.
REPAIR_KINDS = ("file", "adapter", "server")
MCP_SERVER_PACKAGE = "electron_playwright_mcp"
ADAPTER_HOOKS = ("transform_input", "transform_result")


def target_kind(tool: Any) -> str:
    """``library`` (vendored file), ``mcp`` (MCPAgentTool incl. browser tools), ``core`` (installed
    ``strands_tools`` host tool / any other importable file outside the library), ``other``
    (plugin/agent/harness tools without a source file)."""
    from strands.tools.mcp.mcp_agent_tool import MCPAgentTool

    from agent.api.core.tool_observation import wrapped_chain

    if tool is None:
        return "other"
    if any(isinstance(item, MCPAgentTool) for item in wrapped_chain(tool)):
        return "mcp"
    if is_library_tool(tool):
        return "library"
    return "core" if tool_source(tool) is not None else "other"


def _record_context(agent: Agent, tool_use: dict[str, Any], outcome: dict[str, Any]) -> None:
    """Remember recent tool_use blocks per tool (most recent first) for context examples."""
    name = str(tool_use.get("name", ""))
    recorded = dict(agent.state.get(REPAIR_CONTEXT_STATE_KEY) or {})
    entries = list(recorded.get(name) or [])
    entries.insert(0, {"toolUseId": tool_use.get("toolUseId"), "input": tool_use.get("input", {}),
                       "status": outcome.get("status"), "exception": outcome.get("exception")})
    recorded[name] = entries[:MAX_CONTEXT_RECORDED]
    agent.state.set(REPAIR_CONTEXT_STATE_KEY, recorded)


#: Tools of the fixer itself, Ron's control tools and the fixer's harness built-ins: a failure of one
#: of these never starts an investigation (it would be fixer recursion or a Ron defect).
NON_REPAIRABLE_TOOLS = frozenset({
    "record_demonstration", "submit_repair", "todo_write", "read", "write", "edit",
    "tool_catalog", "ask_user", "retrieve_offloaded_content", "strands_manage_background_task",
    "a2a_client", "call_specialist",
})

#: Where investigation starts are delivered. The hook is synchronous and must not await the
#: investigation; it hands the captured evidence to this callable, which the service wires to
#: ``asyncio.create_task`` on the API loop.
StartInvestigation = Callable[["RepairEvidence"], Any]


@dataclass
class RepairEvidence:
    """What the trigger captured at the failure: everything the fixer needs, owner-scoped."""

    user_id: str
    session_id: str
    tool_name: str
    kind: str
    exception_class: str
    count: int
    failing_tool_use_id: str
    tool_use: dict[str, Any]              # the exact failing call (stays inside the owner's fixer)
    outcome: dict[str, Any]               # redacted (``redact_outcome``)
    error: str | None                     # exception text or tool error content
    tool_spec: dict[str, Any] | None
    current_request: str | None           # ``current_request_text(agent.messages)``
    messages: Sequence[Any]               # the session messages at the failure
    browser: str | None
    agent: Any                            # the originating agent (hooks/state); never run concurrently
    observation: bool
    side_effecting: bool
    provider: str | None = None
    model_id: str | None = None
    effort: str | None = None
    captured_at: str = field(default_factory=_now)


def _error_text(event: AfterToolCallEvent, outcome: dict[str, Any]) -> str | None:
    if outcome.get("exception"):
        return str(outcome["exception"])
    result = event.result if isinstance(event.result, dict) else {}
    parts = [str(block.get("text")) for block in result.get("content", []) if isinstance(block, dict) and block.get("text")]
    return "\n".join(parts)[:2000] or None


#: Prefixes the native layers put on an input-validation failure *before* the tool body runs:
#: ``strands.tools.decorator.FunctionToolMetadata.validate_input`` and the MCP server
#: (``mcp/server/lowlevel/server.py``: ``Input validation error: ...``).
_PRE_EXECUTION_ERROR_PREFIXES = ("Validation failed for input parameters", "Input validation error:")


def input_validation_failure(tool: Any, tool_use: dict[str, Any], error: str | None) -> str | None:
    """Why this call never reached the tool body, or ``None`` if it (probably) did.

    A tool call whose arguments do not satisfy the tool's own input schema is rejected by the
    native decorator (``decorator.py``: ``validate_input`` raises ``ValueError`` and the body is
    skipped) or by the MCP server. That is a defect of the *call* — the model/stream delivered
    missing or malformed arguments — not of the tool, so it must not start a fixer. For a native
    decorated tool the decision is made by re-running its Pydantic input model on the exact
    arguments (authoritative, no string matching); the documented error prefixes are the fallback
    for MCP and module tools whose validation happens elsewhere.
    """
    from agent.api.core.tool_observation import wrapped_chain

    raw_input = tool_use.get("input")
    for candidate in wrapped_chain(tool):
        metadata = getattr(candidate, "_metadata", None)
        model = getattr(metadata, "input_model", None)
        if model is None or not hasattr(model, "model_validate"):
            continue
        try:
            model(**(raw_input if isinstance(raw_input, dict) else {}))
        except Exception as exc:  # pydantic ValidationError / TypeError on non-dict input
            return f"input rejected by the tool's schema before execution: {exc}"[:500]
        return None
    text = (error or "").strip()
    if text.startswith("Error: "):
        text = text[len("Error: "):]
    for prefix in _PRE_EXECUTION_ERROR_PREFIXES:
        if text.startswith(prefix):
            return f"input rejected before execution: {text}"[:500]
    return None


class ToolRepairTrigger(HookProvider):
    """Start one investigation when the same failure of a tool reaches ``RON_TOOL_REPAIR_THRESHOLD``.

    ``start`` is the service's non-blocking entry point (``RepairService.investigate``); without it
    the trigger only records the proposal on the agent's state (tests, Live agents without a runtime).
    """

    def __init__(self, config_: RepairConfig | None = None, *, start: StartInvestigation | None = None,
                 browser: str | None = None, user_id: str | None = None, session_id: str | None = None,
                 provider: str | None = None, model_id: str | None = None, effort: str | None = None) -> None:
        self.config = config_ or RepairConfig.from_env()
        self.start = start
        self.browser = browser
        self.user_id, self.session_id = user_id, session_id
        self.provider, self.model_id, self.effort = provider, model_id, effort

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(AfterToolCallEvent, self.after_tool_call, order=REPAIR_HOOK_ORDER)

    def after_tool_call(self, event: AfterToolCallEvent) -> None:
        if not self.config.enabled:
            return
        result = event.result if isinstance(event.result, dict) else {}
        status = str(result.get("status", "error" if event.exception is not None else ""))
        failed = status != "success" or event.exception is not None
        if not failed:
            # Fast path on success: record call inputs without provenance/source disk I/O.
            _record_context(event.agent, dict(event.tool_use), {"status": status, "exception": None})
            return
        outcome = tool_outcome(event)
        _record_context(event.agent, dict(event.tool_use), outcome)
        if outcome["cancelled"] or outcome["retry"]:
            return
        name = outcome["tool_name"]
        if name in NON_REPAIRABLE_TOOLS:
            return
        tool_use = dict(event.tool_use)
        rejected = input_validation_failure(event.selected_tool, tool_use, _error_text(event, outcome))
        if rejected is not None:
            # The body never ran: missing/malformed arguments are a call (model/stream) defect, not a
            # tool defect. The agent already has the validation error as the tool result; never count
            # it toward a repair or start a fixer (a shell fixer for ``shell(command missing)`` repairs nothing).
            logger.warning("tool_name=<%s> | %s; no repair investigation", name, rejected)
            return
        kind = target_kind(event.selected_tool)
        key = f"{name}|{_exception_class(outcome)}"
        counts = dict(event.agent.state.get(REPAIR_COUNTS_STATE_KEY) or {})
        counts[key] = int(counts.get(key, 0)) + 1
        event.agent.state.set(REPAIR_COUNTS_STATE_KEY, counts)
        # The agent gets the error as the tool result and may adjust and retry (Strands "Agent loop": a failed
        # tool goes back to the model "as an error result"); the same failure again starts the fixer.
        if counts[key] < self.config.threshold:
            return
        side_effecting = is_side_effecting(name, tool_use.get("input"))
        existing = event.agent.state.get(REPAIR_REQUEST_STATE_KEY) or {}
        if existing.get("tool_name") == name and existing.get("status") in ("investigating", "approval"):
            return  # one investigation per tool at a time
        from agent.api.core.panel_tools import current_request_text

        spec = getattr(event.selected_tool, "tool_spec", None)
        # BidiAgent has no trace_attributes; the Live trigger carries the identity explicitly.
        traces = dict(getattr(event.agent, "trace_attributes", None) or {})
        evidence = RepairEvidence(
            user_id=str(self.user_id or traces.get("user.id") or ""),
            session_id=str(self.session_id or traces.get("session.id") or ""),
            tool_name=name, kind=kind, exception_class=_exception_class(outcome), count=counts[key],
            failing_tool_use_id=outcome["toolUseId"], tool_use=tool_use,
            outcome=redact_outcome(outcome, tool_use), error=_error_text(event, outcome),
            tool_spec={"name": spec.get("name"), "description": spec.get("description"), "inputSchema": spec.get("inputSchema")}
            if isinstance(spec, dict) else None,
            current_request=current_request_text(list(event.agent.messages)), messages=list(event.agent.messages),
            browser=self.browser, agent=event.agent,
            observation=bool(os.getenv("RON_TOOL_OBSERVATION", "").strip().lower() in {"1", "true", "yes"}),
            side_effecting=side_effecting,
            provider=self.provider, model_id=self.model_id, effort=self.effort,
        )
        event.agent.state.set(REPAIR_REQUEST_STATE_KEY, {
            "id": uuid.uuid4().hex, "tool_name": name, "exception_class": evidence.exception_class, "kind": kind,
            "count": counts[key], "status": "investigating" if self.start else "proposed", "proposed_at": evidence.captured_at,
            "failing_tool_use_id": outcome["toolUseId"], "outcome": evidence.outcome, "observation": evidence.observation,
        })
        logger.warning("tool_name=<%s>, kind=<%s>, count=<%d> | tool failure, investigation %s", name, kind, counts[key],
                       "started" if self.start else "recorded (no repair service)")
        if self.start is not None:
            self.start(evidence)


def pending_proposal(agent: Agent) -> dict[str, Any] | None:
    """The latest repair request on the agent (``proposed`` or ``investigating``), or ``None``."""
    request = agent.state.get(REPAIR_REQUEST_STATE_KEY)
    return dict(request) if isinstance(request, dict) and request.get("status") in ("proposed", "investigating") else None


# --- Context examples -------------------------------------------------------------------------

def select_context_examples(messages: Sequence[dict[str, Any]], tool_name: str, *, n: int = MAX_CONTEXT_EXAMPLES,
                            exclude_tool_use_id: str | None = None) -> list[dict[str, Any]]:
    """Other ``toolUse`` blocks for ``tool_name`` in this user's session, most recent first.

    Each entry is ``{kind: "context", input, toolUseId, dry_run, source: "session"}``; when fewer
    than ``n`` exist the caller (the fixer) must synthesize the remainder from the tool's own input
    schema and label them ``synthetic``.
    """
    found: list[dict[str, Any]] = []
    for message in reversed(list(messages)):
        for block in message.get("content", []) if isinstance(message, dict) else []:
            use = block.get("toolUse") if isinstance(block, dict) else None
            if not isinstance(use, dict) or use.get("name") != tool_name:
                continue
            if exclude_tool_use_id and use.get("toolUseId") == exclude_tool_use_id:
                continue
            found.append({"kind": "context", "source": "session", "toolUseId": use.get("toolUseId"),
                          "input": use.get("input", {}), "dry_run": is_side_effecting(tool_name, use.get("input"))})
            if len(found) >= n:
                return found
    return found


def is_side_effecting(tool_name: str, tool_input: Any) -> bool:
    """Side-effecting calls are demonstrated as dry runs (assert the constructed call, never run it)."""
    from agent.api.core.panel_browser import is_browser_tool

    if is_browser_tool(tool_name) or tool_name.startswith("strands_"):
        return True
    if tool_name == "http_request":
        method = str((tool_input or {}).get("method", "GET")).upper() if isinstance(tool_input, dict) else "GET"
        return method != "GET"
    return tool_name in SIDE_EFFECT_TOOLS


# --- Storage layout ---------------------------------------------------------------------------

def repair_storage(user_id: str) -> Any:
    """Native user-scoped ``Storage`` namespaced under ``tool-repairs/``."""
    return get_user_session_storage(user_id).namespace(STORAGE_PREFIX)


def _tool_key(tool_name: str) -> str:
    if not _TOOL.match(tool_name):
        raise ValueError("Invalid tool name")
    return tool_name


def _rev_key(rev: str) -> str:
    if not _REV.match(rev):
        raise ValueError("Invalid revision id")
    return rev


def new_revision_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dt%H%M%S") + "-" + uuid.uuid4().hex[:6]


async def read_manifest(user_id: str, tool_name: str, rev: str) -> dict[str, Any] | None:
    data = await repair_storage(user_id).read(f"{_tool_key(tool_name)}/{_rev_key(rev)}/manifest.json")
    return json.loads(data) if data else None


async def write_manifest(user_id: str, manifest: dict[str, Any]) -> None:
    tool_name, rev = _tool_key(manifest["tool_name"]), _rev_key(manifest["revision"])
    await repair_storage(user_id).write(f"{tool_name}/{rev}/manifest.json",
                                        json.dumps(manifest, ensure_ascii=False, indent=2).encode())


async def write_revision_files(user_id: str, tool_name: str, rev: str, files: dict[str, bytes]) -> None:
    storage = repair_storage(user_id)
    for relative, data in files.items():
        if not relative or relative.startswith("/") or ".." in Path(relative).parts:
            raise ValueError("Revision file paths must be relative and inside the revision")
        await storage.write(f"{_tool_key(tool_name)}/{_rev_key(rev)}/{relative}", data)


async def read_active(user_id: str, tool_name: str) -> dict[str, Any] | None:
    data = await repair_storage(user_id).read(f"{_tool_key(tool_name)}/active.json")
    return json.loads(data) if data else None


async def list_repairs(user_id: str, tool_name: str | None = None) -> list[dict[str, Any]]:
    storage = repair_storage(user_id)
    keys = await storage.list(_tool_key(tool_name) if tool_name else "")
    manifests: list[dict[str, Any]] = []
    actives: dict[str, dict[str, Any]] = {}
    for key in keys:
        if key.endswith("/manifest.json"):
            data = await storage.read(key)
            if data:
                manifests.append(json.loads(data))
        elif key.endswith("/active.json"):
            data = await storage.read(key)
            if data:
                actives[key.split("/", 1)[0]] = json.loads(data)
    for manifest in manifests:
        active = actives.get(manifest["tool_name"])
        manifest["active"] = bool(active and active.get("revision") == manifest["revision"])
    manifests.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return manifests


def _active_dir(user_id: str) -> Path:
    return config.SESSION_STORAGE_DIR / "repairs" / "active" / _user_scope(user_id).rsplit("/", 1)[-1]


async def materialize_revision(user_id: str, tool_name: str, rev: str) -> Path:
    """Copy the revision's ``files/`` out of storage so the import machinery can load it by path.

    Returns the path of the repaired tool file. The copy lives under
    ``SESSION_STORAGE_DIR/repairs/active/<scope>/<tool>/<rev>/`` (never in the library tree).
    """
    manifest = await read_manifest(user_id, tool_name, rev)
    if manifest is None:
        raise FileNotFoundError(f"Unknown revision {rev!r} for {tool_name!r}")
    storage = repair_storage(user_id)
    prefix = f"{_tool_key(tool_name)}/{_rev_key(rev)}/"
    target_root = _active_dir(user_id) / tool_name / rev
    for key in await storage.list(prefix):
        relative = key[len(prefix):]
        if not any(relative.startswith(f"{folder}/") for folder in ("files", "adapter", "server", "tests")):
            continue
        data = await storage.read(key)
        if data is None:
            continue
        target = target_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(target.write_bytes, data)
    repair_kind = manifest.get("repair_kind", "file")
    if repair_kind == "file":
        written = target_root / "files" / str(manifest.get("source_path") or "")
        if not manifest.get("source_path") or not written.is_file():
            raise FileNotFoundError(f"Revision {rev!r} has no file for {manifest.get('source_path')!r}")
        return written
    if repair_kind == "adapter":
        written = target_root / "adapter" / f"{tool_name}.py"
        if not written.is_file():
            raise FileNotFoundError(f"Revision {rev!r} has no adapter module")
        return written
    server_dir = target_root / "server"
    if not (server_dir / MCP_SERVER_PACKAGE).is_dir():
        raise FileNotFoundError(f"Revision {rev!r} has no repaired {MCP_SERVER_PACKAGE} package")
    return server_dir


_MARKER_CACHE_LOCK = threading.Lock()
_MARKER_CACHE: dict[tuple[str, str, str], dict[str, Any] | None] = {}


def _read_marker(user_id: str, tool_name: str) -> dict[str, Any] | None:
    cache_key = (str(config.SESSION_STORAGE_DIR), user_id, tool_name)
    with _MARKER_CACHE_LOCK:
        if cache_key in _MARKER_CACHE:
            cached = _MARKER_CACHE[cache_key]
            return dict(cached) if cached is not None else None
    marker = _active_dir(user_id) / tool_name / "active.json"
    result: dict[str, Any] | None = None
    if marker.is_file():
        try:
            result = json.loads(marker.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            result = None
    with _MARKER_CACHE_LOCK:
        _MARKER_CACHE[cache_key] = result
    return dict(result) if result is not None else None


def active_revision_file(user_id: str, tool_name: str, vendored_path: Path) -> Path | None:
    """Synchronous lookup used by the catalog loader: the materialized active ``file`` revision."""
    active = _read_marker(user_id, tool_name)
    if active is None or active.get("repair_kind", "file") != "file":
        return None
    candidate = _active_dir(user_id) / tool_name / str(active.get("revision", "")) / "files" / str(active.get("source_path", ""))
    return candidate if active.get("source_path") and candidate.is_file() else None


def active_adapter_file(user_id: str, tool_name: str) -> tuple[Path, str] | None:
    """The materialized active ``adapter`` module for a tool, if any: ``(path, revision)``."""
    active = _read_marker(user_id, tool_name)
    if active is None or active.get("repair_kind") != "adapter":
        return None
    candidate = _active_dir(user_id) / tool_name / str(active.get("revision", "")) / "adapter" / f"{tool_name}.py"
    return (candidate, str(active.get("revision"))) if candidate.is_file() else None


def active_server_dirs(user_id: str) -> list[Path]:
    """Materialized ``server`` revisions active for this user (newest first): directories that
    contain a repaired ``electron_playwright_mcp`` package, to be put on the user's server PYTHONPATH."""
    root = _active_dir(user_id)
    found: list[tuple[str, Path]] = []
    if root.is_dir():
        for marker in root.glob("*/active.json"):
            try:
                active = json.loads(marker.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if active.get("repair_kind") != "server":
                continue
            server_dir = marker.parent / str(active.get("revision", "")) / "server"
            if (server_dir / MCP_SERVER_PACKAGE).is_dir():
                found.append((str(active.get("activated_at", "")), server_dir))
    return [path for _, path in sorted(found, reverse=True)]


def browser_server_env(user_id: str) -> dict[str, str]:
    """Extra env for THIS user's browser MCP server process: the repaired package first on PYTHONPATH."""
    dirs = active_server_dirs(user_id)
    if not dirs:
        return {}
    return {"PYTHONPATH": os.pathsep.join(str(path) for path in dirs)}


def revision_resolver(user_id: str) -> Callable[[str, Path], Path | None]:
    return lambda name, path: active_revision_file(user_id, name, path)


def _write_active_marker(user_id: str, tool_name: str, active: dict[str, Any] | None) -> None:
    marker = _active_dir(user_id) / tool_name / "active.json"
    marker.parent.mkdir(parents=True, exist_ok=True)
    if active is None:
        marker.unlink(missing_ok=True)
    else:
        marker.write_text(json.dumps(active), encoding="utf-8")
    with _MARKER_CACHE_LOCK:
        _MARKER_CACHE[(str(config.SESSION_STORAGE_DIR), user_id, tool_name)] = dict(active) if active is not None else None


# --- Diagnosis --------------------------------------------------------------------------------

async def diagnose(session_id: str, *, model: Any) -> dict[str, Any] | None:
    """``strands_evals`` diagnosis over the in-memory exporter (requires ``RON_TOOL_OBSERVATION=1``).

    Returns the ``DiagnosisResult`` as JSON, or ``None`` when no spans are retained for the session.
    ``diagnose_session`` is synchronous (``detect_failures`` -> ``analyze_root_cause``), so it runs
    in a worker thread.
    """
    from agent.api.core.tool_observation import setup_evals_exporter

    exporter = setup_evals_exporter()
    if exporter is None:
        return None
    from strands_evals.detectors import diagnose_session
    from strands_evals.mappers import StrandsInMemorySessionMapper

    spans = [span for span in exporter.get_finished_spans()
             if span.attributes and str(span.attributes.get("session.id", "")) == session_id]
    if not spans:
        return None
    session = StrandsInMemorySessionMapper().map_to_session(spans, session_id)
    result = await asyncio.to_thread(diagnose_session, session, model=model)
    return result.model_dump(mode="json")


def route_fix(fix_type: str, *, source_path: str | None, kind: str = "library") -> str:
    """CAT-51 routing: which outcome a classified fix leads to.

    ``repair``: a user-scoped revision (file, adapter or server, see ``REPAIR_KINDS``) — every
    target kind qualifies. ``needs_maintainer`` only when nothing user-scoped can carry the fix: a
    provider system prompt (``configs/*.json``) or a defect in Ron's own wrapper code (``core/*``)
    that an adapter cannot sit in front of.
    """
    if fix_type not in FIX_TYPES:
        raise ValueError(f"fix_type must be one of {FIX_TYPES}")
    if kind not in TARGET_KINDS:
        raise ValueError(f"kind must be one of {TARGET_KINDS}")
    if fix_type == "SYSTEM_PROMPT_FIX":
        return "needs_maintainer"
    if fix_type == "WRAPPER_FIX":
        return "repair" if source_path and not Path(source_path).is_absolute() and not source_path.startswith("core/") \
            else "needs_maintainer"
    return "repair"


# --- Fixer run --------------------------------------------------------------------------------

@dataclass
class RepairRun:
    user_id: str
    session_id: str
    tool_name: str
    revision: str
    workspace: Path
    manifest: dict[str, Any]
    demonstrations: list[dict[str, Any]] = field(default_factory=list)
    submitted: bool = False
    sandbox: str = "none"
    container: str | None = None


#: One Docker container per fixer run; the harness's built-in shell/read/write/edit route through it.
#: ``deploy/repair-replica/`` builds the versioned Ron replica image (Ubuntu, Python, Node, Electron,
#: Xvfb, both halves of electron-playwright-mcp); ``python:3.12-slim`` is the minimal fallback that
#: still verifies pure-Python library tools.
SANDBOX_IMAGE = os.getenv("RON_TOOL_REPAIR_SANDBOX_IMAGE", "python:3.12-slim")
SANDBOX_WORKDIR = "/workspace"
#: Per-container bounds (``docker run`` flags). The sandbox never joins the host network: the
#: replica's own automation listeners live inside its network namespace, so a repaired call cannot
#: reach the user's live Electron, the API or the Docker socket.
SANDBOX_LIMITS = {
    "memory": os.getenv("RON_TOOL_REPAIR_SANDBOX_MEMORY", "4g"),
    "cpus": os.getenv("RON_TOOL_REPAIR_SANDBOX_CPUS", "2"),
    "pids": os.getenv("RON_TOOL_REPAIR_SANDBOX_PIDS", "512"),
    "network": os.getenv("RON_TOOL_REPAIR_SANDBOX_NETWORK", "bridge"),
    "shm": os.getenv("RON_TOOL_REPAIR_SANDBOX_SHM", "1g"),
}


def _mount_sources(run: RepairRun) -> list[tuple[Path, str, bool]]:
    """``(host_path, container_path, read_only)`` binds: the repair workspace writable at /workspace,
    everything the fixer may read (library, Ron's core, installed strands_tools, the MCP server
    package) read-only under /sources."""
    from agent.api.core.panel_agent import PROJECT_TOOLS_DIR

    binds = [(run.workspace, SANDBOX_WORKDIR, False), (PROJECT_TOOLS_DIR, "/sources/tools", True)]
    for name, path in fixer_sources().items():
        binds.append((path, f"/sources/{name}", True))
    return binds


def sandbox_run_args(run: RepairRun, container: str) -> list[str]:
    """The ``docker run`` command for one investigation's container (bounded, no host network)."""
    args = ["docker", "run", "-d", "--rm", "--name", container, "-w", SANDBOX_WORKDIR,
            "--memory", SANDBOX_LIMITS["memory"], "--cpus", SANDBOX_LIMITS["cpus"],
            "--pids-limit", SANDBOX_LIMITS["pids"], "--network", SANDBOX_LIMITS["network"],
            "--shm-size", SANDBOX_LIMITS["shm"], "--security-opt", "no-new-privileges",
            "--label", "ron.repair=1", "--label", f"ron.repair.revision={run.revision}"]
    for host, inside, read_only in _mount_sources(run):
        args += ["-v", f"{host.resolve()}:{inside}{':ro' if read_only else ''}"]
    args += [SANDBOX_IMAGE, "sleep", "infinity"]
    return args


ACTIVE_INDEX_KEY = "active_index.json"


async def _read_active_index(user_id: str) -> dict[str, dict[str, Any]] | None:
    data = await repair_storage(user_id).read(ACTIVE_INDEX_KEY)
    if not data:
        return None
    try:
        parsed = json.loads(data)
    except (ValueError, UnicodeDecodeError):
        return None
    tools = parsed.get("tools") if isinstance(parsed, dict) else None
    return tools if isinstance(tools, dict) else {}


async def _update_active_index(user_id: str, tool_name: str, active: dict[str, Any] | None) -> None:
    tools = await _read_active_index(user_id)
    index: dict[str, dict[str, Any]] = dict(tools) if tools is not None else {}
    if active is None:
        index.pop(tool_name, None)
    else:
        index[tool_name] = active
    await repair_storage(user_id).write(
        ACTIVE_INDEX_KEY,
        json.dumps({"version": 1, "tools": index}, ensure_ascii=False).encode("utf-8"),
    )


def create_sandbox(run: RepairRun) -> tuple[Any, str]:
    """``(environment, kind)`` for one run: a fresh SDK ``DockerSandbox`` (``docker run`` of
    ``SANDBOX_IMAGE`` with the binds/bounds of ``sandbox_run_args``) when Docker works, otherwise the
    SDK's ``NotASandboxLocalEnvironment`` (kind ``local``; ``fixer_paths`` then points the fixer at
    the real host paths). The kind is shown to the user with the result."""
    from strands.sandbox.docker import DockerSandbox
    from strands.sandbox.not_a_sandbox_local_environment import NotASandboxLocalEnvironment

    if shutil.which("docker"):
        container = f"ron-repair-{run.revision}"
        try:
            subprocess.run(sandbox_run_args(run, container), check=True, capture_output=True)
            run.container = container
            return DockerSandbox(container, working_dir=SANDBOX_WORKDIR), "docker"
        except (subprocess.SubprocessError, OSError) as error:
            detail = getattr(error, "stderr", b"") or b""
            logger.warning("error=<%s> | Docker unavailable; the fixer runs in the local environment",
                           (detail.decode(errors="replace") if isinstance(detail, bytes) else str(detail)).strip()[:300] or error)
    return NotASandboxLocalEnvironment(), "local"


def fixer_paths(run: RepairRun) -> dict[str, str]:
    """Where the fixer finds things: container paths under Docker, real host paths locally."""
    if run.sandbox == "docker":
        paths = {"workspace": SANDBOX_WORKDIR, "tools": "/sources/tools"}
        paths.update({name: f"/sources/{name}" for name in fixer_sources()})
        return paths
    from agent.api.core.panel_agent import PROJECT_TOOLS_DIR

    paths = {"workspace": str(run.workspace.resolve()), "tools": str(PROJECT_TOOLS_DIR.resolve())}
    paths.update({name: str(path.resolve()) for name, path in fixer_sources().items()})
    return paths


def destroy_sandbox(run: RepairRun) -> None:
    if run.container:
        subprocess.run(["docker", "rm", "-f", run.container], capture_output=True, check=False)
        run.container = None


def mcp_server_package_dir() -> Path | None:
    """The installed ``electron_playwright_mcp`` package directory (editable sibling checkout in dev)."""
    try:
        import electron_playwright_mcp

        path = Path(str(electron_playwright_mcp.__file__)).resolve().parent
        return path if path.is_dir() else None
    except ImportError:
        return None


def fixer_sources() -> dict[str, Path]:
    """Read-only snapshots the fixer may inspect besides the library: Ron's core code, Strands'
    vended tools and the sibling ``electron-playwright-mcp`` server when its checkout exists."""
    sources: dict[str, Path] = {"core": CORE_DIR}
    try:
        import strands.vended_tools as vended_tools

        installed = Path(str(vended_tools.__file__)).resolve().parent
        if installed.is_dir():
            sources["vended_tools"] = installed
    except ImportError:  # pragma: no cover
        pass
    package = mcp_server_package_dir()
    if package is not None:
        sources["mcp"] = package.parent
    return sources


def artifact_digest(files: dict[str, bytes]) -> str:
    """sha256 over the sorted revision files (path + content): what an approval is bound to."""
    digest = hashlib.sha256()
    for relative in sorted(files):
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(files[relative])
        digest.update(b"\0")
    return digest.hexdigest()


def approval_token(user_id: str, tool_name: str, revision: str, base_sha256: str | None, digest: str) -> str:
    """Approval binds owner, tool, revision, base file sha and artifact digest; ``activate`` recomputes it."""
    raw = "\n".join([user_id, tool_name, revision, base_sha256 or "", digest])
    return hashlib.sha256(raw.encode()).hexdigest()


def _repair_tools(run: RepairRun) -> list[AgentTool]:
    """``record_demonstration`` and ``submit_repair``: the fixer's application tools."""

    @tool
    async def record_demonstration(kind: str, input: dict[str, Any], expected: str, actual: str, status: str,
                                   dry_run: bool = False, source: str = "session") -> dict[str, Any]:
        """Record one verified demonstration of the repaired tool run in the sandbox.

        Args:
            kind: ``failing`` (the exact recorded failing request) or ``context`` (one of the four
                context examples).
            input: The exact tool input used.
            expected: What the call should produce.
            actual: What it produced in the sandbox (or the asserted constructed call for a dry run).
            status: ``passed`` or ``failed``.
            dry_run: True when the call was asserted but not executed (side-effecting tools).
            source: ``session`` when taken from the user's session, ``synthetic`` when derived from
                the tool's input schema.
        """
        if kind not in ("failing", "context") or status not in ("passed", "failed") or source not in ("session", "synthetic"):
            raise ValueError("kind must be failing|context, status passed|failed, source session|synthetic")
        entry = {"kind": kind, "input": input, "expected": expected, "actual": actual, "status": status,
                 "dry_run": bool(dry_run), "source": source, "sandbox": run.sandbox, "recorded_at": _now()}
        run.demonstrations.append(entry)
        return {"recorded": len(run.demonstrations), "sandbox": run.sandbox}

    @tool
    async def submit_repair(status: str, fix_type: str, summary: str, reflection: dict[str, Any],
                            wrapper_audit: dict[str, Any], diff: str = "", test_file: str = "",
                            repair_kind: str = "") -> dict[str, Any]:
        """Submit the repair: writes the manifest and the repaired files from /workspace to the user's
        durable tool-repairs storage. Nothing is activated; the user decides.

        Args:
            status: ``verified`` (all demonstrations passed in a sandbox and pytest is green),
                ``failed``, ``not_reproducible`` (the recorded exception did not reproduce),
                ``needs_maintainer`` (only for a system-prompt defect or a Oubli wrapper defect no
                adapter can sit in front of) or ``unverified`` (no isolated sandbox was available).
            fix_type: SYSTEM_PROMPT_FIX | TOOL_DESCRIPTION_FIX | OTHERS | WRAPPER_FIX.
            summary: One paragraph the user will read.
            reflection: Answers to the seven SOP reflection questions, keyed "1".."7".
            wrapper_audit: ``{direct_call, wrapped_call, conclusion}`` from the two sandbox reproductions.
            diff: The smallest unified diff applied.
            test_file: Relative path of the pytest file under /workspace/tests.
            repair_kind: ``file`` (repaired copy at /workspace/files/<source_path>; library tools),
                ``adapter`` (/workspace/adapter/<tool>.py with transform_input/transform_result;
                any tool incl. MCP/browser), ``server`` (repaired MCP server package under
                /workspace/server/electron_playwright_mcp/; browser tools). Defaults to ``file``
                for library tools, ``adapter`` otherwise.
        """
        if status not in REVISION_STATUSES:
            raise ValueError(f"status must be one of {REVISION_STATUSES}")
        if fix_type not in FIX_TYPES:
            raise ValueError(f"fix_type must be one of {FIX_TYPES}")
        kind = run.manifest.get("target_kind", "library")
        repair_kind = repair_kind or ("file" if kind == "library" else "adapter")
        if repair_kind not in REPAIR_KINDS:
            raise ValueError(f"repair_kind must be one of {REPAIR_KINDS}")
        if repair_kind == "file" and kind != "library":
            raise ValueError("repair_kind=file is only possible for library tools; use adapter or server")
        if repair_kind == "server" and kind != "mcp":
            raise ValueError("repair_kind=server is only possible for MCP/browser tools")
        route = route_fix(fix_type, source_path=run.manifest.get("source_path"), kind=kind)
        if route == "needs_maintainer" and status == "verified":
            status = "needs_maintainer"
        if status == "verified":
            # A local (no-container) run can be verified too; the panel shows the sandbox kind
            # beside Approve, so the user decides with that information.
            failing = [d for d in run.demonstrations if d["kind"] == "failing"]
            context = [d for d in run.demonstrations if d["kind"] == "context"]
            if not failing or any(d["status"] != "passed" for d in run.demonstrations) or len(context) < MAX_CONTEXT_EXAMPLES:
                raise ValueError("verified requires the failing demonstration plus four passed context demonstrations")
        files: dict[str, bytes] = {}
        for folder in ("files", "adapter", "server", "tests"):
            folder_root = run.workspace / folder
            if folder_root.is_dir():
                for path in folder_root.rglob("*.py"):
                    files[f"{folder}/{path.relative_to(folder_root).as_posix()}"] = path.read_bytes()
        if status in ("verified", "unverified"):
            if repair_kind == "file" and f"files/{run.manifest['source_path']}" not in files:
                raise ValueError(f"/workspace/files/{run.manifest['source_path']} must contain the repaired tool")
            if repair_kind == "adapter":
                adapter_key = f"adapter/{run.tool_name}.py"
                if adapter_key not in files:
                    raise ValueError(f"/workspace/{adapter_key} must define transform_input and/or transform_result")
                validate_adapter_source(files[adapter_key].decode("utf-8"))
            if repair_kind == "server" and not any(key.startswith(f"server/{MCP_SERVER_PACKAGE}/") for key in files):
                raise ValueError(f"/workspace/server/{MCP_SERVER_PACKAGE}/ must contain the repaired server package")
        if route == "needs_maintainer" and not (diff.strip() or summary.strip()):
            raise ValueError("needs_maintainer requires at least a summary of the diagnosis (and a diff when possible)")
        digest = artifact_digest(files)
        run.manifest.update({
            "status": status, "fix_type": fix_type, "route": route, "repair_kind": repair_kind, "summary": summary,
            "reflection": reflection, "wrapper_audit": wrapper_audit, "diff": diff, "test_file": test_file,
            "demonstrations": run.demonstrations, "sandbox": run.sandbox, "submitted_at": _now(), "files": sorted(files),
            "artifact_digest": digest,
            "approval_token": approval_token(run.user_id, run.tool_name, run.revision, run.manifest.get("base_sha256"), digest)
            if status == "verified" else None,
        })
        await write_revision_files(run.user_id, run.tool_name, run.revision, files)
        await write_manifest(run.user_id, run.manifest)
        run.submitted = True
        return {"revision": run.revision, "status": status, "route": route, "files": sorted(files)}

    return [record_demonstration, submit_repair]


def validate_adapter_source(source: str) -> None:
    """Reject an adapter that is not a plain module defining the allowed hooks."""
    import ast

    tree = ast.parse(source)
    names = {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    if not names & set(ADAPTER_HOOKS):
        raise ValueError(f"adapter must define at least one of {ADAPTER_HOOKS}")


def load_adapter(path: Path) -> Any:
    """Import a user's adapter module from its materialized file (isolated module name)."""
    import importlib.util

    name = f"ron_tool_adapters.{hashlib.sha256(str(path).encode()).hexdigest()[:16]}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot import adapter {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    validate_adapter_source(path.read_text(encoding="utf-8"))
    return module


class RepairAdapter(HookProvider):
    """Applies this user's approved ``adapter`` revision through Strands' tool-call hooks.

    ``transform_input(input: dict) -> dict`` rewrites ``BeforeToolCallEvent.tool_use`` ("Modify tool parameters
    before execution") and ``transform_result(result: dict, input: dict) -> dict`` rewrites
    ``AfterToolCallEvent.result`` ("Modify the tool result"), both writable in the SDK (``hooks/events.py``) and
    honoured on the foreground and background tool paths (``tools/executors/_executor.py``). Either may be sync or
    async. The active revision is read at call time, so Approve and Roll back take effect on the next tool call;
    other users and the shared tool are unaffected.
    """

    def __init__(self, user_id: str) -> None:
        super().__init__()
        self.user_id = user_id
        self._loaded: dict[tuple[Path, str], Any] = {}

    @override
    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(BeforeToolCallEvent, self.before_tool_call)
        registry.add_callback(AfterToolCallEvent, self.after_tool_call)

    def _active(self, tool_name: str) -> Any | None:
        found = active_adapter_file(self.user_id, tool_name)
        if found is None:
            return None
        if found not in self._loaded:
            self._loaded[found] = load_adapter(found[0])
        return self._loaded[found]

    async def before_tool_call(self, event: BeforeToolCallEvent) -> None:
        transform = getattr(self._active(event.tool_use["name"]), "transform_input", None)
        if transform is None:
            return
        value = transform(dict(event.tool_use["input"] or {}))
        use = event.tool_use.copy()
        use["input"] = await value if asyncio.iscoroutine(value) else value
        event.tool_use = use

    async def after_tool_call(self, event: AfterToolCallEvent) -> None:
        if event.result is None:
            return
        transform = getattr(self._active(event.tool_use["name"]), "transform_result", None)
        if transform is None:
            return
        value = transform(dict(event.result), dict(event.tool_use["input"] or {}))
        event.result = await value if asyncio.iscoroutine(value) else value


FIXER_PROVIDER, FIXER_MODEL, FIXER_EFFORT = "mistral", "mistral-5-flash", None
"""The fixer's fallback model when evidence and env overrides are unset."""


def _resolve_fixer_selection(evidence: RepairEvidence | None) -> tuple[str, str, str | None]:
    """``(provider, model_id, effort)``: evidence -> ``RON_TOOL_REPAIR_*`` env -> ``default_selection()``."""
    from agent.api.core import panel_agent

    if evidence is not None and (evidence.model_id or evidence.provider):
        model_id = evidence.model_id or (
            panel_agent.provider_default_model(evidence.provider) if evidence.provider else FIXER_MODEL  # type: ignore[arg-type]
        )
        provider = evidence.provider or panel_agent.infer_provider(model_id) or FIXER_PROVIDER
        return provider, model_id, evidence.effort
    env_provider = os.getenv("RON_TOOL_REPAIR_PROVIDER", "").strip() or None
    env_model = os.getenv("RON_TOOL_REPAIR_MODEL", "").strip() or None
    env_effort = os.getenv("RON_TOOL_REPAIR_EFFORT", "").strip() or None
    if env_model or env_provider:
        model_id = env_model or (
            panel_agent.provider_default_model(env_provider) if env_provider else FIXER_MODEL  # type: ignore[arg-type]
        )
        provider = env_provider or panel_agent.infer_provider(model_id) or FIXER_PROVIDER
        return provider, model_id, env_effort
    selection = panel_agent.default_selection()
    if selection is not None:
        return selection[0], selection[1], None
    return FIXER_PROVIDER, FIXER_MODEL, FIXER_EFFORT


def build_fixer(run: RepairRun, *, model_id: str, effort: str | None = None,
                provider: str | None = None,
                build_model: Callable[..., Any] | None = None,
                sandbox_factory: Callable[[RepairRun], tuple[Any, str]] | None = None,
                a2a_agents: Sequence[str] | None = None,
                sandbox: tuple[Any, str] | None = None,
                steering: Any = None, failure_note: Any = None) -> Agent:
    """One ``create_harness`` call. ``steering`` is the originating session's ``UserSteering`` intervention, so the
    user can message the fixer from the panel like any other running agent. Its conversation lives in its own
    ``SnapshotSessionManager`` session (``tool-fixer-<revision>``), so a fresh instance built with the same arguments
    restores it on construction; ``failure_note`` tells that instance why the last one stopped."""
    from agent.api.core import panel_agent

    builder = build_model or panel_agent.build_model
    resolved_provider = provider or panel_agent.infer_provider(model_id)
    if resolved_provider is None:
        raise RuntimeError("No model provider is configured for the tool fixer.")
    model = builder(resolved_provider, model_id, effort, hosted_tools=True)
    run.workspace.mkdir(parents=True, exist_ok=True)
    for folder in ("files", "adapter", "server", "tests"):
        (run.workspace / folder).mkdir(exist_ok=True)
    environment, run.sandbox = sandbox or (sandbox_factory or create_sandbox)(run)
    tools: list[Any] = [*_repair_tools(run)]
    # Native A2A over fixer-only peers (never Ron's own /a2a agent, which runs host tools).
    tools.extend(fixer_a2a_tools(a2a_agents))
    from strands.vended_plugins.skills import AgentSkills

    from agent.api.core.teaching import agent_skills
    from agent.api.core.use_skill import with_use_skill

    skills = agent_skills(run.user_id, "tool-fixer")
    # Like every Oubli agent: the harness's own subagent and the use_skill agent tool (core/use_skill.py), whose
    # children are rebuilt from these same create_harness arguments, so they run in the same sandbox.
    harness: dict[str, Any] = {
        "model": model, "tools": tools,
        "plugins": ensure_pacific_clock([failure_note] if failure_note is not None else None),
        "builtin_tools": {
            "*": False,
            "shell": True,
            "read": True,
            "write": True,
            "edit": True,
            "programmatic_tool_caller": True,
            "subagent": True,
        },
        "builtin_plugins": ["environment"] if run.sandbox == "docker" else [],
        "sandbox": environment, "skills": AgentSkills(skills=[*skills]), "caching": None,
        "interventions": [steering] if steering is not None else None,
    }
    harness["tools"] = with_use_skill(create_harness, {**harness, "memory": False, "session": False}, skills)
    return create_harness(
        **harness, instructions=FIXER_PROMPT + MEMORY_PROTOCOL,
        memory=brain_memory(run.user_id, "tool-fixer"),
        session=SnapshotSessionManager(session_id=f"tool-fixer-{run.revision}", storage=get_user_session_storage(run.user_id)),
        callback_handler=None, load_tools_from_directory=False,
        name=FIXER_NAME,
        description="Reproduces a failed Oubli tool, repairs it in its workspace and submits a revision for the user's approval.",
    )


FIXER_PROMPT = """You are Oubli's tool fixer. Your input is a native Agent SOP ("Repairing a Broken Tool") with
its parameters in <user-input>; run it in order and call submit_repair exactly once. The user decides
in Oubli's panel whether a verified revision is applied; the user applies it.

Your shell, read, write and edit tools run inside an isolated workspace (a Docker container when available, or
the local workspace otherwise). Read-only mounts in Docker: /sources/tools (vendored tool library),
/sources/core (Oubli's core code), /sources/vended_tools (Strands vended tools), /sources/mcp (browser MCP
server package). /workspace is the only writable area. Install what you need with pip inside the sandbox.
A demonstration against a live server is a dry run. Count a demonstration as passed when you ran it; a belief
that code works isn't one."""


def sop_parameters(run: RepairRun, request: dict[str, Any], failing_use: dict[str, Any] | None,
                   context: list[dict[str, Any]], diagnosis: dict[str, Any] | None) -> str:
    """The SOP's ``user_input``: every parameter the SOP declares, as a readable block."""
    schema = run.manifest.get("tool_spec")
    kind = run.manifest.get("target_kind", "library")
    source_path = run.manifest.get("source_path")
    paths = fixer_paths(run)
    ws, lib = paths["workspace"], paths["tools"]
    core, mcp, installed = paths.get("core", "(Oubli core)"), paths.get("mcp", "(MCP package)"), paths.get("vended_tools", "(vended_tools)")
    if kind == "library":
        location = f"Source: {lib}/{source_path} (sha256 {run.manifest['base_sha256']}). A copy is at {ws}/files/{source_path}; edit the copy only."
    elif kind == "mcp":
        location = ("Target kind: MCP tool (browser/MCP server). Two user-scoped repairs are possible: "
                    f"(a) repair_kind=server — the server package is copied at {ws}/server/{MCP_SERVER_PACKAGE}/ "
                    f"(original at {mcp}); edit the copy. (b) repair_kind=adapter — write {ws}/adapter/<tool>.py with "
                    "transform_input(input) and/or transform_result(result, input) to fix the call boundary. "
                    f"Audit Oubli's wrapper in {core} (panel_browser.py, panel_tools.py). You have no browser: "
                    "unit-test the adapter/server logic directly with pytest; live-browser demonstrations are dry runs.")
    elif kind == "core":
        location = (f"Target kind: core host tool (installed file {source_path} under {installed}). Installed code is not "
                    f"edited: write {ws}/adapter/<tool>.py (repair_kind=adapter) with transform_input/transform_result. "
                    f"Audit the wrapper in {core}.")
    else:
        location = (f"Target kind: plugin/agent tool without a source file. Write {ws}/adapter/<tool>.py "
                    f"(repair_kind=adapter) with transform_input/transform_result; audit {core}.")
    location += (f" Your workspace is {ws} (the only place you write). Put tests under {ws}/tests."
                 + ("" if run.sandbox == "docker" else
                    " You are running without a container: this is the live API host, so keep changes inside the workspace "
                    "and leave services and the user's browser as they are."))
    parts = [
        f"tool_name: {run.tool_name}",
        f"target_kind: {kind}",
        f"revision: {run.revision}",
        f"source_path: {source_path}",
        f"base_sha256: {run.manifest.get('base_sha256')}",
        f"sandbox: {run.sandbox}",
        location,
        "outcome: " + json.dumps(request.get("outcome"), ensure_ascii=False),
        f"failures_counted_this_session: {request.get('count')}",
        "failing_request: " + json.dumps(failing_use or {"input": {}}, ensure_ascii=False),
        f"context_examples ({len(context)} from this session; synthesize the rest from tool_spec as source=synthetic, "
        f"{MAX_CONTEXT_EXAMPLES} in total): " + json.dumps(context, ensure_ascii=False),
    ]
    if request.get("error"):
        parts.append("error_text: " + json.dumps(str(request["error"])[:2000], ensure_ascii=False))
    if request.get("current_request"):
        parts.append("user_request_at_failure: " + json.dumps(str(request["current_request"])[:1500], ensure_ascii=False))
    if request.get("browser"):
        parts.append(f"browser_target_at_failure: {request['browser']} (the sandbox cannot reach it)")
    if schema:
        parts.append("tool_spec: " + json.dumps(schema, ensure_ascii=False)[:6000])
    if diagnosis is not None:
        parts.append("diagnosis (strands_evals): " + json.dumps(diagnosis, ensure_ascii=False)[:12000])
    else:
        parts.append("diagnosis: none (no retained observation spans); work from outcome and reproduce in the sandbox")
    return "\n".join(parts)


def sop_task(run: RepairRun, request: dict[str, Any], failing_use: dict[str, Any] | None,
             context: list[dict[str, Any]], diagnosis: dict[str, Any] | None, *, sop_prompt: str | None = None) -> str:
    """The fixer's single input: the native Agent SOP prompt (``Run this SOP: <agent-sop name=...>
    <content>…</content><user-input>…</user-input></agent-sop>``) rendered by the pinned
    ``strands_agents_sops`` MCP server with the repair parameters as ``user_input``."""
    parameters = sop_parameters(run, request, failing_use, context, diagnosis)
    if sop_prompt is not None:  # tests: a pre-rendered SOP body
        return f"Run this SOP:\n<agent-sop name=\"{SOP_NAME}\">\n<content>\n{sop_prompt}\n</content>\n<user-input>\n{parameters}\n</user-input>\n</agent-sop>"
    return native_sop_prompt(SOPS_DIR, parameters, name=SOP_NAME)


@dataclass
class Investigation:
    """One background repair: the run, what triggered it, and its asyncio task."""

    run: RepairRun
    evidence: RepairEvidence
    state: str = "investigating"          # investigating -> approval | done
    result: dict[str, Any] | None = None
    task: asyncio.Task[dict[str, Any]] | None = None
    #: The create_harness fixer of this run (``build_fixer``), streamed in this process.
    fixer: Agent | None = None
    started_at: str = field(default_factory=_now)

    def summary(self) -> dict[str, Any]:
        manifest = self.run.manifest
        return {"revision": self.run.revision, "tool_name": self.run.tool_name, "state": self.state,
                "started_at": self.started_at, "result": self.result,
                "evidence": {"kind": self.evidence.kind, "exception_class": self.evidence.exception_class,
                             "count": self.evidence.count, "session_id": self.evidence.session_id},
                "artifact": {"status": manifest.get("status"), "summary": manifest.get("summary"), "diff": manifest.get("diff"),
                             "repair_kind": manifest.get("repair_kind"), "target_kind": manifest.get("target_kind"),
                             "demonstrations": manifest.get("demonstrations", []), "sandbox": self.run.sandbox,
                             "route": manifest.get("route"),
                             "approval_token": manifest.get("approval_token") if self.state == "approval" else None}}


class RepairService:
    """Runs one ``create_harness`` fixer per failing ``(user, tool)`` in the background.

    ``trigger()`` is the hook every agent registers; on a failure it calls ``investigate()``, which
    starts ``_run`` as an asyncio task and returns immediately. ``_run`` builds the fixer, streams
    ``fixer.stream_async(sop_task)`` (progress goes to the originating session through the bound
    emitter), and ends with the stored manifest. A ``verified`` result waits for the user's Approve
    in the panel (``POST /tools/repairs/{tool}/activate`` with the approval token); nothing is
    applied without it.
    """

    def __init__(self, config_: RepairConfig | None = None, *,
                 reload_live_sessions: Callable[..., Any] | None = None) -> None:
        self.config = config_ or RepairConfig.from_env()
        self._reload_live_sessions = reload_live_sessions
        self._by_key: dict[tuple[str, str], Investigation] = {}
        self._results: dict[tuple[str, str], dict[str, Any]] = {}
        #: Set by ``shutdown``: a fixer stopped by it stays ``investigating`` for this host's next start.
        self._closing = False
        self._resumed: set[str] = set()
        self._emit: Callable[[str, str, dict[str, Any]], Any] | None = None
        self._steering: Callable[[str, str], Any] | None = None
        # Test seams (production uses panel_agent.build_model / create_sandbox / the native SOP server).
        self.build_model: Callable[..., Any] | None = None
        self.sandbox_factory: Callable[[RepairRun], tuple[Any, str]] | None = None
        self.sop_prompt: str | None = None

    def bind_emitter(self, emit: Callable[[str, str, dict[str, Any]], Any]) -> None:
        """``emit(user_id, session_id, payload)`` delivers repair events to the originating session."""
        self._emit = emit

    def bind_steering(self, steering: Callable[[str, str], Any]) -> None:
        """``steering(user_id, session_id)`` returns the originating session's ``UserSteering`` intervention."""
        self._steering = steering

    def trigger(self, *, browser: str | None = None, user_id: str | None = None, session_id: str | None = None,
                provider: str | None = None, model_id: str | None = None, effort: str | None = None) -> ToolRepairTrigger:
        """The hook to register on an agent (carries the session's active model provider)."""
        return ToolRepairTrigger(self.config, start=self.investigate, browser=browser, user_id=user_id,
                                 session_id=session_id, provider=provider, model_id=model_id, effort=effort)

    # -- inspection ---------------------------------------------------------------------------

    def status(self, user_id: str, tool_name: str) -> dict[str, Any]:
        investigation = self._by_key.get((user_id, tool_name))
        if investigation is not None and investigation.task is not None and not investigation.task.done():
            return {"state": investigation.state, "investigation": investigation.summary()}
        return {"state": "idle", "last": self._results.get((user_id, tool_name))}

    def active(self, user_id: str) -> list[dict[str, Any]]:
        return [inv.summary() for (owner, _), inv in self._by_key.items()
                if owner == user_id and (inv.state == "approval" or (inv.task is not None and not inv.task.done()))]

    async def wait(self, user_id: str, tool_name: str) -> dict[str, Any] | None:
        investigation = self._by_key.get((user_id, tool_name))
        return await investigation.task if investigation is not None and investigation.task is not None else None

    # -- start --------------------------------------------------------------------------------

    def investigate(self, evidence: RepairEvidence) -> Investigation | None:
        """Start one background repair (idempotent per ``(user, tool)``). Never blocks the caller."""
        if not self.config.enabled or not evidence.user_id or not evidence.session_id:
            logger.warning("tool_name=<%s> | repair not started: missing user/session id", evidence.tool_name)
            return None
        key = (evidence.user_id, _tool_key(evidence.tool_name))
        current = self._by_key.get(key)
        if current is not None and current.task is not None and not current.task.done():
            return None
        source_agent = evidence.agent
        registered = source_agent.tool_registry.registry.get(evidence.tool_name) if source_agent is not None else None
        if source_agent is None or registered is None:
            logger.warning("tool_name=<%s> | repair not started: tool not registered", evidence.tool_name)
            return None
        request = {"tool_name": evidence.tool_name, "count": evidence.count, "exception_class": evidence.exception_class,
                   "outcome": evidence.outcome, "observation": evidence.observation,
                   "failing_tool_use_id": evidence.failing_tool_use_id, "error": evidence.error,
                   "current_request": evidence.current_request, "browser": evidence.browser}
        run = self._prepare(evidence.user_id, evidence.session_id, evidence.tool_name, tool_source(registered), registered,
                            request, evidence.kind)
        investigation = Investigation(run=run, evidence=evidence)
        self._by_key[key] = investigation
        source_agent.state.set(REPAIR_REQUEST_STATE_KEY, {
            **(source_agent.state.get(REPAIR_REQUEST_STATE_KEY) or {}), "tool_name": evidence.tool_name,
            "status": "investigating", "revision": run.revision,
        })
        investigation.task = asyncio.get_running_loop().create_task(
            self._run(investigation, request), name=f"tool-repair-{evidence.user_id}-{evidence.tool_name}")
        logger.warning("tool_name=<%s>, revision=<%s> | repair started", evidence.tool_name, run.revision)
        return investigation

    async def start(self, *, user_id: str, session_id: str, tool_name: str, session_messages: Sequence[dict[str, Any]],
                    agent: Agent | None, provider: str | None = None, model_id: str | None = None,
                    effort: str | None = None, **_: Any) -> dict[str, Any]:
        """``POST /tools/repairs``: repair a tool the user names, from the session's recorded failure."""
        if not self.config.enabled:
            raise RuntimeError("RON_TOOL_REPAIR=0: tool repair is disabled")
        if agent is None:
            raise ValueError("A live session is required")
        registered = agent.tool_registry.registry.get(tool_name)
        if registered is None:
            raise ValueError(f"{tool_name!r} is not registered in this session")
        key = (user_id, _tool_key(tool_name))
        if (current := self._by_key.get(key)) is not None and current.task is not None and not current.task.done():
            raise RuntimeError(f"A repair of {tool_name!r} is already running for this user")
        request = agent.state.get(REPAIR_REQUEST_STATE_KEY) or {}
        if request.get("tool_name") != tool_name:
            request = {}
        recorded = ((agent.state.get(REPAIR_CONTEXT_STATE_KEY) or {}).get(tool_name) or [{}])[0]
        failing_use = {"toolUseId": recorded.get("toolUseId", ""), "name": tool_name, "input": recorded.get("input", {})}
        from agent.api.core.panel_tools import current_request_text

        spec = getattr(registered, "tool_spec", None)
        evidence = RepairEvidence(
            user_id=user_id, session_id=session_id, tool_name=tool_name, kind=target_kind(registered),
            exception_class=str(request.get("exception_class") or "error"), count=int(request.get("count") or 0),
            failing_tool_use_id=str(request.get("failing_tool_use_id") or failing_use["toolUseId"]),
            tool_use=failing_use, outcome=dict(request.get("outcome") or {"tool_name": tool_name}),
            error=recorded.get("exception"),
            tool_spec={"name": spec.get("name"), "inputSchema": spec.get("inputSchema")} if isinstance(spec, dict) else None,
            current_request=current_request_text(list(session_messages)), messages=list(session_messages), browser=None,
            agent=agent, observation=bool(request.get("observation")), side_effecting=is_side_effecting(tool_name, failing_use["input"]),
            provider=provider, model_id=model_id, effort=effort,
        )
        investigation = self.investigate(evidence)
        if investigation is None:
            raise RuntimeError("The repair could not be started")
        return {"revision": investigation.run.revision, "tool_name": tool_name, "state": "investigating"}

    async def cancel(self, user_id: str, tool_name: str) -> dict[str, Any]:
        investigation = self._by_key.get((user_id, _tool_key(tool_name)))
        if investigation is None or investigation.task is None or investigation.task.done():
            raise LookupError(f"No running repair of {tool_name!r} for this user")
        if investigation.fixer is not None:
            investigation.fixer.cancel(cancel_background_tasks=True)  # native Agent.cancel(): stops foreground and background tasks
        investigation.task.cancel()
        return investigation.summary()

    def decline(self, user_id: str, tool_name: str, rev: str | None = None) -> dict[str, Any]:
        """The user declined a verified revision: nothing is applied, the panel closes it."""
        investigation = self._by_key.get((user_id, _tool_key(tool_name)))
        if investigation is None or investigation.state != "approval" or (rev and investigation.run.revision != rev):
            raise LookupError(f"No repair of {tool_name!r} is waiting for approval")
        investigation.state = "done"
        investigation.run.manifest["status"] = "declined"
        self._record_state(investigation)
        return investigation.summary()

    async def applied(self, user_id: str, tool_name: str, rev: str) -> None:
        """``/activate`` succeeded: the revision is live; agents learn it once from ``revision_notice``."""
        investigation = self._by_key.get((user_id, _tool_key(tool_name)))
        if investigation is None or investigation.run.revision != rev:
            return
        investigation.state = "done"
        investigation.run.manifest["status"] = "active"
        self._record_state(investigation)

    async def shutdown(self) -> None:
        self._closing = True
        tasks = [inv.task for inv in self._by_key.values() if inv.task is not None and not inv.task.done()]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    # -- the run ------------------------------------------------------------------------------

    async def _notify(self, investigation: Investigation, payload: dict[str, Any]) -> None:
        if self._emit is None:
            return
        try:
            await _maybe_await(self._emit(investigation.evidence.user_id, investigation.evidence.session_id,
                                          {"revision": investigation.run.revision, "tool_name": investigation.run.tool_name, **payload}))
        except Exception:
            logger.exception("revision=<%s> | repair event delivery failed", investigation.run.revision)

    def _record_state(self, investigation: Investigation) -> None:
        """Keep the originating agent's repair request in step (one investigation per tool at a time)."""
        agent = investigation.evidence.agent
        if agent is None:
            return
        try:
            agent.state.set(REPAIR_REQUEST_STATE_KEY, {**(agent.state.get(REPAIR_REQUEST_STATE_KEY) or {}),
                                                       "tool_name": investigation.run.tool_name, "status": investigation.state,
                                                       "revision": investigation.run.revision})
        except Exception:
            logger.exception("revision=<%s> | repair state update failed", investigation.run.revision)

    def _result(self, run: RepairRun) -> dict[str, Any]:
        manifest = run.manifest
        return {"revision": run.revision, "tool_name": run.tool_name, "status": manifest.get("status"),
                "summary": manifest.get("summary", ""), "demonstrations": manifest.get("demonstrations", []),
                "sandbox": run.sandbox, "route": manifest.get("route"), "repair_kind": manifest.get("repair_kind"),
                "target_kind": manifest.get("target_kind"), "diff": manifest.get("diff", ""),
                "approval_token": manifest.get("approval_token"), "artifact_digest": manifest.get("artifact_digest")}

    async def _run(self, investigation: Investigation, request: dict[str, Any], resume: bool = False) -> dict[str, Any]:
        """One repair. ``resume``: a fixer this host was running when it stopped; a fresh instance restores its
        session and continues it (``resume_interrupted``)."""
        run, evidence = investigation.run, investigation.evidence
        try:
            await asyncio.to_thread(self._copy_workspace_sources, run)
            await write_manifest(run.user_id, run.manifest)
            await self._notify(investigation, {"investigating": {"kind": run.manifest.get("target_kind"), "count": evidence.count,
                                                                  "exception_class": evidence.exception_class}})
            self._record_state(investigation)
            fixer_provider, fixer_model_id, fixer_effort = _resolve_fixer_selection(evidence)
            diagnosis = run.manifest.get("diagnosis")
            if not resume:
                try:
                    from agent.api.core import panel_agent

                    diag_builder = self.build_model or panel_agent.build_model
                    diagnosis = await diagnose(run.session_id, model=diag_builder(fixer_provider, fixer_model_id, None, hosted_tools=False))
                except Exception as error:
                    logger.info("error=<%s> | diagnosis unavailable; fixer works from recorded outcomes", error)
                run.manifest["diagnosis"] = diagnosis
            failing_use = {"toolUseId": evidence.tool_use.get("toolUseId"), "input": evidence.tool_use.get("input", {})}
            context = select_context_examples(evidence.messages, run.tool_name, exclude_tool_use_id=evidence.failing_tool_use_id)
            task_text: str | list[Any] = [] if resume else await asyncio.to_thread(
                sop_task, run, request, failing_use, context, diagnosis, sop_prompt=self.sop_prompt)
            note = FailureNote()
            steering = self._steering(evidence.user_id, evidence.session_id) if self._steering is not None else None
            sandbox: tuple[Any, str] | None = None

            def new_fixer() -> Agent:
                # Every instance: the same create_harness arguments, the same sandbox and the same Strands session.
                return build_fixer(run, provider=fixer_provider, model_id=fixer_model_id, effort=fixer_effort,
                                   build_model=self.build_model, sandbox_factory=self.sandbox_factory,
                                   a2a_agents=self.config.a2a_agents, sandbox=sandbox, steering=steering, failure_note=note)

            fixer = await asyncio.to_thread(new_fixer)
            sandbox = (fixer.sandbox, run.sandbox)
            investigation.fixer = fixer
            if resume:
                note.arm("The server restarted while you were working on this repair.", fixer)
            logger.warning("tool_name=<%s>, revision=<%s>, provider=<%s>, model=<%s> | fixer started",
                           run.tool_name, run.revision, fixer_provider, fixer_model_id)

            async def drive() -> None:
                # The documented streaming call (Strands "Async iterators"). Strands' retry strategy retries
                # throttling and timeouts; any other failure, a context overflow the conversation manager could
                # not reduce included, gets a fresh fixer on the same session, which the SnapshotSessionManager
                # restores on construction, and [] continues it, told why the last one stopped, every time,
                # until the fixer submits, ends or is cancelled (as the Squad lead, deep_research._execute).
                nonlocal fixer
                prompt = task_text
                recoveries = 0
                while True:
                    try:
                        async for event in fixer.stream_async(prompt):
                            if "result" not in event:
                                await self._notify(investigation, {"event": event})
                        return
                    except Exception as error:
                        if run.submitted:
                            return  # the fixer's work is in; a failure after submit_repair changes nothing
                        recoveries += 1
                        logger.warning("tool_name=<%s>, revision=<%s>, recovery=<%d>, error=<%s> | respawning the fixer on the same session",
                                       run.tool_name, run.revision, recoveries, error)
                        fixer.cancel(cancel_background_tasks=True)
                        await asyncio.to_thread(fixer.cleanup)
                        fixer = await asyncio.to_thread(new_fixer)
                        investigation.fixer, prompt = fixer, []
                        note.arm(error, fixer)

            if self.config.timeout_s is not None:
                await asyncio.wait_for(drive(), timeout=self.config.timeout_s)
            else:
                await drive()
            if not run.submitted:
                run.manifest.update({"status": "failed", "summary": "The fixer ended without calling submit_repair."})
        except asyncio.CancelledError:
            if self._closing:
                raise  # the manifest stays investigating, so this host's next start continues the fixer
            run.manifest.update({"status": "cancelled", "summary": "The repair was cancelled."})
        except asyncio.TimeoutError:
            run.manifest.update({"status": "failed", "summary": f"The repair exceeded {self.config.timeout_s}s and was stopped."})
        except Exception as error:
            logger.exception("tool_name=<%s>, revision=<%s> | repair failed", run.tool_name, run.revision)
            run.manifest.update({"status": "failed", "summary": f"{type(error).__name__}: {error}"[:500]})
        finally:
            run.manifest.setdefault("demonstrations", run.demonstrations)
            run.manifest["sandbox"] = run.sandbox
            if investigation.fixer is not None:
                investigation.fixer.cancel(cancel_background_tasks=True)
                try:
                    await asyncio.to_thread(investigation.fixer.cleanup)
                except Exception:
                    logger.exception("fixer cleanup failed")
            await asyncio.to_thread(destroy_sandbox, run)
            try:
                await write_manifest(run.user_id, run.manifest)
            except Exception:
                logger.exception("manifest write failed")
        result = self._result(run)
        investigation.result = result
        self._results[(run.user_id, run.tool_name)] = result
        status = run.manifest.get("status")
        investigation.state = "approval" if status == "verified" else "done"
        self._record_state(investigation)
        logger.warning("tool_name=<%s>, revision=<%s>, status=<%s> | repair finished", run.tool_name, run.revision, status)
        await self._notify(investigation, {"approval" if status == "verified" else "ready": result})
        return result

    async def resume_interrupted(self, user_id: str) -> int:
        """Once per user per process: every repair this host was running when it stopped (its stored manifest still
        says ``investigating``) continues on a fresh fixer restored from its own Strands session."""
        if not self.config.enabled or user_id in self._resumed:
            return 0
        self._resumed.add(user_id)
        count = 0
        for manifest in await list_repairs(user_id):
            if manifest.get("status") != "investigating" or manifest.get("host") != _host():
                continue
            key = (user_id, _tool_key(manifest["tool_name"]))
            if (current := self._by_key.get(key)) is not None and current.task is not None and not current.task.done():
                continue
            run = RepairRun(user_id=user_id, session_id=manifest["session_id"], tool_name=manifest["tool_name"],
                            revision=manifest["revision"], workspace=_workspace(user_id, manifest["revision"]), manifest=manifest)
            request: dict[str, Any] = manifest.get("request") or {}
            evidence = RepairEvidence(
                user_id=user_id, session_id=run.session_id, tool_name=run.tool_name, kind=manifest.get("target_kind") or "library",
                exception_class=str(request.get("exception_class") or "error"), count=int(request.get("count") or 0),
                failing_tool_use_id="", tool_use={}, outcome=dict(request.get("outcome") or {}), error=None,
                tool_spec=manifest.get("tool_spec"), current_request=request.get("current_request"), messages=[],
                browser=request.get("browser"), agent=None, observation=bool(request.get("observation")), side_effecting=False)
            investigation = Investigation(run=run, evidence=evidence)
            self._by_key[key] = investigation
            investigation.task = asyncio.get_running_loop().create_task(
                self._run(investigation, request, resume=True), name=f"tool-repair-{user_id}-{run.tool_name}")
            logger.warning("tool_name=<%s>, revision=<%s> | repair resumed after a restart", run.tool_name, run.revision)
            count += 1
        return count

    def _prepare(self, user_id: str, session_id: str, tool_name: str, source: dict[str, Any] | None, registered: Any,
                 request: dict[str, Any], kind: str = "library") -> RepairRun:
        revision = new_revision_id()
        workspace = _workspace(user_id, revision)
        workspace.mkdir(parents=True, exist_ok=True)
        source_path = source["path"] if source is not None else None
        spec = getattr(registered, "tool_spec", None)
        manifest = {
            "tool_name": tool_name, "revision": revision, "target_kind": kind,
            "source_path": source_path, "base_sha256": source["sha256"] if source is not None else None,
            "session_id": session_id, "owner_id": user_id, "created_at": _now(), "status": "investigating", "sop": SOP_NAME,
            "host": _host(),
            "request": {k: v for k, v in request.items() if k in ("count", "exception_class", "outcome", "observation", "current_request", "browser")},
            "tool_spec": {"name": spec.get("name"), "inputSchema": spec.get("inputSchema")} if isinstance(spec, dict) else None,
            "demonstrations": [], "reflection": {}, "wrapper_audit": {}, "diagnosis": None,
        }
        return RepairRun(user_id=user_id, session_id=session_id, tool_name=tool_name, revision=revision,
                         workspace=workspace, manifest=manifest)

    @staticmethod
    def _copy_workspace_sources(run: RepairRun) -> None:
        from agent.api.core.panel_agent import PROJECT_TOOLS_DIR

        workspace = run.workspace
        workspace.mkdir(parents=True, exist_ok=True)
        kind = run.manifest.get("target_kind", "library")
        source_path = run.manifest.get("source_path")
        if kind == "library" and source_path is not None:
            vendored = PROJECT_TOOLS_DIR / source_path
            target = workspace / "files" / source_path
            target.parent.mkdir(parents=True, exist_ok=True)
            if vendored.is_file():
                shutil.copyfile(vendored, target)
        (workspace / "adapter").mkdir(exist_ok=True)
        if kind == "mcp":
            package = mcp_server_package_dir()
            if package is not None:
                shutil.copytree(
                    package,
                    workspace / "server" / MCP_SERVER_PACKAGE,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git", "node_modules", "*.egg-info"),
                    dirs_exist_ok=True,
                )


async def _maybe_await(value: Any) -> None:
    if asyncio.iscoroutine(value) or asyncio.isfuture(value):
        await value


# --- Activate / rollback ------------------------------------------------------------------

class RevisionConflict(RuntimeError):
    """The vendored file or the artifact changed since the repair was verified (HTTP 409)."""


async def activate(user_id: str, tool_name: str, rev: str, *, approval_token_: str | None = None) -> dict[str, Any]:
    """Re-check owner, base sha, artifact digest and approval token; write ``active.json``;
    materialize the revision.

    Raises:
        FileNotFoundError: unknown revision.
        ValueError: the revision is not verified, or the token is missing.
        PermissionError: another owner, or a token that does not match the verified artifact.
        RevisionConflict: the library file or the stored files changed since verification.
    """
    from agent.api.core.panel_agent import PROJECT_TOOLS_DIR

    manifest = await read_manifest(user_id, tool_name, rev)
    if manifest is None:
        raise FileNotFoundError(f"Unknown revision {rev!r} for {tool_name!r}")
    if manifest.get("owner_id") not in (None, user_id):
        raise PermissionError("This revision belongs to another user")
    if manifest.get("status") not in ("verified", "active", "rolled_back"):
        raise ValueError(f"Revision {rev!r} is {manifest.get('status')!r}; only verified revisions can be activated")
    repair_kind = manifest.get("repair_kind", "file")
    if repair_kind == "file":
        if not manifest.get("source_path"):
            raise ValueError(f"Revision {rev!r} has no source_path")
        vendored = PROJECT_TOOLS_DIR / manifest["source_path"]
        current_sha = file_sha256(vendored) if vendored.is_file() else None
        if current_sha != manifest["base_sha256"]:
            raise RevisionConflict("The library file changed since this repair was verified; re-run the repair")
    # The artifact in storage must still be the one that was verified (digest), and the approval
    # must have been given for exactly that artifact (token).
    storage = repair_storage(user_id)
    prefix = f"{_tool_key(tool_name)}/{_rev_key(rev)}/"
    files: dict[str, bytes] = {}
    for key in await storage.list(prefix):
        relative = key[len(prefix):]
        if any(relative.startswith(f"{folder}/") for folder in ("files", "adapter", "server", "tests")):
            data = await storage.read(key)
            if data is not None:
                files[relative] = data
    digest = artifact_digest(files)
    if manifest.get("artifact_digest") and digest != manifest["artifact_digest"]:
        raise RevisionConflict("The stored revision files changed since this repair was verified")
    expected = manifest.get("approval_token") or approval_token(user_id, tool_name, rev, manifest.get("base_sha256"), digest)
    if approval_token_ is None:
        raise ValueError("Activation requires the approval token of the verified artifact")
    if approval_token_ != expected:
        raise PermissionError("The approval token does not match this verified artifact")
    revision_file = await materialize_revision(user_id, tool_name, rev)
    active = {"revision": rev, "activated_at": _now(), "base_sha256": manifest.get("base_sha256"),
              "activated_by": user_id, "source_path": manifest.get("source_path"), "repair_kind": repair_kind,
              "target_kind": manifest.get("target_kind", "library"), "artifact_digest": digest}
    await repair_storage(user_id).write(f"{_tool_key(tool_name)}/active.json", json.dumps(active).encode())
    await _update_active_index(user_id, tool_name, active)
    _write_active_marker(user_id, tool_name, active)
    manifest["status"] = "active"
    manifest["activated_at"] = active["activated_at"]
    await write_manifest(user_id, manifest)
    return {**active, "revision_file": str(revision_file)}


async def rollback(user_id: str, tool_name: str) -> dict[str, Any]:
    """Remove ``active.json`` so the vendored file is used again (restart recovery is automatic)."""
    active = await read_active(user_id, tool_name)
    await repair_storage(user_id).delete(f"{_tool_key(tool_name)}/active.json")
    await _update_active_index(user_id, tool_name, None)
    _write_active_marker(user_id, tool_name, None)
    if active is not None:
        manifest = await read_manifest(user_id, tool_name, str(active.get("revision", "")))
        if manifest is not None:
            manifest["status"] = "rolled_back"
            manifest["rolled_back_at"] = _now()
            await write_manifest(user_id, manifest)
    return {"tool_name": tool_name, "previous": active, "rolled_back_at": _now()}


_RESTORED_USERS_LOCK = threading.Lock()
_RESTORED_USERS: set[tuple[int, str, str]] = set()
_RESTORE_INFLIGHT: dict[tuple[int, str, str], asyncio.Task[int]] = {}


async def restore_active_markers(user_id: str) -> int:
    """After a restart: read ``active_index.json`` first (zero ``list_bucket_tree`` on cold users)."""
    from agent.api.core.panel_storage import get_panel_storage

    count = 0
    index = await _read_active_index(user_id)
    if index is not None:
        for tool_name, active in index.items():
            if not isinstance(active, dict) or not active.get("revision"):
                continue
            await materialize_revision(user_id, tool_name, str(active["revision"]))
            _write_active_marker(user_id, tool_name, active)
            count += 1
    with _RESTORED_USERS_LOCK:
        _RESTORED_USERS.add((id(get_panel_storage()), str(config.SESSION_STORAGE_DIR), user_id))
    return count


async def ensure_active_markers_restored(user_id: str) -> int:
    """Restore a user's active repair markers once per (storage, session_dir, user_id), single-flight."""
    from agent.api.core.panel_storage import get_panel_storage

    key = (id(get_panel_storage()), str(config.SESSION_STORAGE_DIR), user_id)
    with _RESTORED_USERS_LOCK:
        if key in _RESTORED_USERS:
            return 0
        inflight = _RESTORE_INFLIGHT.get(key)
        if inflight is None:
            inflight = asyncio.create_task(restore_active_markers(user_id))
            _RESTORE_INFLIGHT[key] = inflight
    try:
        return await asyncio.shield(inflight)
    finally:
        with _RESTORED_USERS_LOCK:
            if _RESTORE_INFLIGHT.get(key) is inflight and inflight.done():
                _RESTORE_INFLIGHT.pop(key, None)


def revision_notice_render(user_id: str) -> Callable[[InjectionContext], str | None]:
    """The ``ContextInjector`` render: announce each activated revision once per live session.

    Delivery is tracked in ``agent.state[REPAIR_NOTICES_STATE_KEY]``; the text is folded into the
    next user-turn model call only and never written to ``agent.messages``.
    """

    def render(context: InjectionContext) -> str | None:
        announced = set(context.state.get(REPAIR_NOTICES_STATE_KEY) or [])
        pending: list[str] = []
        root = _active_dir(user_id)
        if root.is_dir():
            for marker in root.glob("*/active.json"):
                try:
                    active = json.loads(marker.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                token = f"{marker.parent.name}@{active.get('revision')}"
                if token not in announced:
                    pending.append(f"`{marker.parent.name}` was repaired and the user-scoped revision "
                                   f"{active.get('revision')} is active in this session from the next invocation.")
                    announced.add(token)
        if not pending:
            return None
        context.state.set(REPAIR_NOTICES_STATE_KEY, sorted(announced))
        return "\n".join(pending)

    return render


def revision_notice(user_id: str) -> ContextInjector:
    """``ContextInjector(trigger="userTurn")`` over :func:`revision_notice_render`."""
    return ContextInjector(revision_notice_render(user_id), trigger="userTurn", name="ron:tool-repair-notice")


__all__ = [
    "ADAPTER_HOOKS", "FIX_TYPES",
    "fixer_a2a_tools", "MCP_SERVER_PACKAGE", "REPAIR_KINDS", "TARGET_KINDS", "active_adapter_file",
    "active_server_dirs", "browser_server_env", "fixer_sources", "load_adapter", "mcp_server_package_dir",
    "target_kind", "validate_adapter_source", "REPAIR_CONTEXT_STATE_KEY", "REPAIR_COUNTS_STATE_KEY", "REPAIR_HOOK_ORDER", "REPAIR_NOTICES_STATE_KEY",
    "REPAIR_REQUEST_STATE_KEY", "REVISION_STATUSES", "RepairConfig", "RepairRun", "RepairService", "RepairEvidence",
    "Investigation", "NON_REPAIRABLE_TOOLS", "approval_token", "artifact_digest", "fixer_paths", "sandbox_run_args",
    "RepairAdapter", "RevisionConflict", "SOP_NAME", "ToolRepairTrigger", "activate", "active_revision_file", "build_fixer", "sop_parameters", "sop_task",
    "create_sandbox", "destroy_sandbox", "diagnose", "ensure_active_markers_restored", "is_side_effecting", "list_repairs", "materialize_revision", "pending_proposal",
    "read_active", "read_manifest", "repair_storage", "restore_active_markers", "revision_notice", "revision_notice_render", "revision_resolver",
    "rollback", "route_fix", "select_context_examples", "write_manifest",
]
