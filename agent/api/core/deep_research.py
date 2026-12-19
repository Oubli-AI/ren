"""Squad: one lead agent that builds its own Strands graphs and swarms, run in the background.

The lead is ``strands_harness.create_harness(...)`` holding Strands' vended ``graph`` and ``swarm`` tools
(``strands.vended_tools.make_graph`` and ``make_swarm``): for each run it decides which agents the work needs and how
they connect, and the tool builds and runs that ``Graph`` or ``Swarm`` (Multi-agent tools,
https://strandsagents.com/docs/user-guide/concepts/multi-agent/multi-agent-tools/). Each child is built by the
tools' default builder from the model's ``AgentSpec``: open instructions, the lead's model and the tools the model
picks from the lead's own (``strands.multiagent.spec``).

- Session: one ``SnapshotSessionManager`` on the lead
  (https://strandsagents.com/docs/user-guide/concepts/agents/session-management/).
- Steering: a message the user sends the lead or any running agent of its graphs, swarms and subagent reaches that
  agent at its next model call, through Strands' ``Guide`` intervention (``core/user_steering.py``).
- Streaming: the lead's ``stream_async`` events, each graph and swarm reaching it as its tool's stream, kept with the
  docs' own filter pattern (Event Serialization, https://strandsagents.com/docs/user-guide/concepts/streaming/).

What the run must leave in its workspace (``OUTCOME_FILES``) is what Ren reads to show it: report.md as a Document,
a Slidev deck under slides/, grid.json as a spreadsheet, or an app listed under Applications.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import AsyncIterator, Callable, Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
import html
import io
import json
import logging
from pathlib import Path
import re
import shutil
import sys
import time
from typing import Any, Final, Literal, NotRequired, TypedDict
import uuid

from PIL import Image
from strands import Agent
from strands.models import Model
from strands.multiagent import Fixed
from strands.multiagent.base import MultiAgentResult, NodeResult
from strands.session import SnapshotSessionManager
from strands.tools.mcp import MCPClient, MCPServerConfig
from strands.types.content import ContentBlock
from strands.types.tools import AgentTool
from strands.types.exceptions import StorageError
from strands.types.session import encode_bytes_values
from strands.vended_plugins.todos import Todos
from strands.vended_tools.graph import make_graph
from strands.vended_tools.swarm import make_swarm
from strands_harness import BuiltinToolsConfig, create_harness

from agent.api.core import config as app_config
from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.coding_agent import coding_tools
from agent.api.core.context_agent import OPENCODE_BUILD, Application, register_application_tool
from agent.api.core.dreaming import MEMORY_PROTOCOL, brain_memory
from agent.api.core.failure_note import FailureNote
from agent.api.core.grid import GRID_JSON, GRID_MARKDOWN, grid_block_html, grid_from_json
from agent.api.core.media_understanding import EMBED_TABS_MARKDOWN, markdown_to_html
from agent.api.core.panel_agent import (
    PROVIDERS,
    ProviderName,
    build_model,
    default_selection,
    infer_provider,
    provider_default_model,
)
from agent.api.core.retry_policy import (
    RunBudgetHook,
    TransientModelRetryStrategy,
    backoff_delay,
    is_transient_model_error,
)
from agent.api.core.panel_storage import get_user_session_storage
from agent.api.core.panel_tools import installed_http_request
from agent.api.core.render_ui_tool import render_workflow, workflow_block_html, workflow_graph
from agent.api.core.ren_mcp import local_computer_clients, local_prompt_section
from agent.api.core.threads import owner_uuid
from agent.api.core.user_steering import ROOT, SUBAGENT, Steer, UserSteering, node_changes
from agent.api.core.web_tools import hosted_web_clients, places_search

logger = logging.getLogger(__name__)

ResearchDepth = Literal["fast", "low", "medium", "high", "xhigh", "max"]
VALID_DEPTHS: Final[tuple[ResearchDepth, ...]] = ("fast", "low", "medium", "high", "xhigh", "max")
DEFAULT_DEPTH: Final[ResearchDepth] = "medium"
#: The levels runs were saved with before these: the lowest, the default and the highest.
LEGACY_DEPTHS: Final[dict[str, ResearchDepth]] = {"standard": "low", "deep": "medium", "exhaustive": "max", "ultra": "max"}
RunStatus = Literal["running", "completed", "failed", "cancelled"]
#: What a Squad run ends in: a report is a Document; a deck is a Slidev deck beside the report it is written from; a
#: datagrid is a spreadsheet, which opens as a Document too.
Outcome = Literal["report", "deck", "datagrid", "web_app", "website", "mobile_app"]
VALID_OUTCOMES: Final[tuple[Outcome, ...]] = ("report", "deck", "datagrid", "web_app", "website", "mobile_app")
#: The outcomes whose run writes report.md.
REPORT_OUTCOMES: Final[frozenset[Outcome]] = frozenset({"report", "deck"})
#: The outcomes OpenCode builds on Ren's workspace computer, offered only while it is configured.
BUILD_OUTCOMES: Final[frozenset[Outcome]] = frozenset({"web_app", "website", "mobile_app"})
DEFAULT_OUTCOME: Final[Outcome] = "report"
JsonDict = dict[str, object]

#: The Deep Research skill library, installed by the Skills CLI (``skills-lock.json`` records each source).
DEEP_RESEARCH_SKILLS_DIR: Final[Path] = (
    Path(__file__).resolve().parents[2] / "skills" / "deep-research" / ".agents" / "skills"
)

_RUNS_PREFIX: Final[str] = "deep_research/runs"
_SAVE_INTERVAL_SECONDS: Final[float] = 20.0

#: The files Ren reads from a run's workspace (``get_run``, ``report_document`` and the run page) and their formats.
_REPORT_FILE: Final[str] = (
    "report.md, which Ren turns into a Document in the user's Squad folder: its first heading is the Document's "
    "title; a chart is an image in figures/, written as ![Caption](figures/<name>.png); a workflow is a ```workflow "
    'fence holding {"title": ..., "steps": [...], "connections": [...]} (`render_workflow` draws one). '
    f"{EMBED_TABS_MARKDOWN} {GRID_MARKDOWN}"
)
OUTCOME_FILES: Final[dict[Outcome, str]] = {
    "report": f"Write {_REPORT_FILE}",
    "deck": (
        f"Write {_REPORT_FILE}\nThe deck is a Slidev project in the workspace: slides.md at its root with "
        "`routerMode: hash` in its headmatter, built with `slidev build --out slides --base ./` (Ren opens "
        "slides/index.html) and exported with `slidev export --output slides.pdf`."
    ),
    "datagrid": f"Write grid.json, the spreadsheet Ren opens, with Python (`json.dump`) as {GRID_JSON}",
    "web_app": "",
    "website": "",
    "mobile_app": "",
}

#: What a build outcome has OpenCode make.
BUILD_NOTES: Final[dict[Outcome, str]] = {
    "web_app": "Build a web app: an interactive tool that does what the inquiry asks, for the person who asked, its "
    "features and data grounded in the run's research. It opens in Ren's browser from Applications.",
    "website": "Build a website: the pages the inquiry asks for, their copy written from the run's research (every "
    "fact as the research states it, its source linked where a fact appears), designed for its subject. It opens in "
    "Ren's browser from Applications.",
    "mobile_app": "Build an Android app that does what the inquiry asks, its features and data grounded in the run's "
    "research. Register it with the APK's full path: it shows under Applications on Ren's home on the user's phone, "
    "where a tap installs it.",
}


def available_outcomes() -> tuple[Outcome, ...]:
    """All outcomes are available in-process (apps build via ``coding_agent.build_software``)."""
    return VALID_OUTCOMES


def build_note(outcome: Outcome, user_id: str) -> str:
    """A build outcome's instructions using the in-process ``build_software`` tool."""
    del user_id
    return (
        f"{BUILD_NOTES[outcome]}\n"
        "Use `build_software(project_name=..., kind=..., brief=..., workspace_dir=...)` directly in-process.\n"
        + OPENCODE_BUILD
    )


class Selection(TypedDict):
    provider: str | None
    model_id: str | None
    reasoning_effort: str | None


class RunMeta(TypedDict):
    session_id: str
    user_id: str
    query: str
    context: str
    title: str
    depth: ResearchDepth
    #: Missing on a run saved before outcomes, which made a report.
    outcome: NotRequired[Outcome]
    status: RunStatus
    active: bool
    created_at: str
    updated_at: str
    completed_at: str | None
    selection: Selection
    error: str | None
    document_id: str | None
    #: The app a build outcome's run listed under Applications (``Application``), once it has.
    application: NotRequired[JsonDict]


@dataclass
class _Run:
    meta: RunMeta
    events: list[JsonDict] = field(default_factory=list)
    changed: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task[None] | None = None
    steering: UserSteering | None = None
    #: The graph and swarm nodes started and not yet stopped, by node id.
    running: set[str] = field(default_factory=set)
    persisted_count: int = 0
    chunk_index: int = 0
    save_lock: asyncio.Lock = field(default_factory=asyncio.Lock)


_RUNS: dict[tuple[str, str], _Run] = {}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _provider_name(value: str | None) -> ProviderName | None:
    return next((name for name in PROVIDERS if name == value), None)


def resolve_selection(provider: str | None = None, model_id: str | None = None) -> tuple[ProviderName, str] | None:
    """The run's provider and model: the request's, then ``RON_DEEP_RESEARCH_*``, then Ren's default."""
    chosen_provider = _provider_name(provider or app_config.RON_DEEP_RESEARCH_PROVIDER)
    chosen_model = model_id or app_config.RON_DEEP_RESEARCH_MODEL
    if chosen_provider is not None:
        return chosen_provider, chosen_model or provider_default_model(chosen_provider)
    if chosen_model:
        inferred = infer_provider(chosen_model)
        return (inferred, chosen_model) if inferred is not None else None
    return default_selection()


def artifacts_dir(session_id: str) -> Path:
    """The run's workspace: the lead and every agent it starts read and write their files here."""
    return app_config.RON_DEEP_RESEARCH_ARTIFACTS_DIR / session_id


def build_research_model(provider: ProviderName, model_id: str, reasoning_effort: str | None = None) -> Model:
    """The chosen model, as the panel builds it."""
    return build_model(provider, model_id, reasoning_effort, hosted_tools=False)


#: The harness built-ins a Squad agent can be given, with the lead's settings for them.
SQUAD_BUILTINS: Final[tuple[str, ...]] = ("shell", "read", "write", "edit", "programmatic_tool_caller")


def squad_builtins(chosen: Collection[str]) -> BuiltinToolsConfig:
    """The harness built-ins of a Squad agent given the ``chosen`` tools; each has its own ``subagent``."""
    return {
        "*": False, "subagent": True, "shell": "shell" in chosen, "read": "read" in chosen,
        "write": "write" in chosen, "edit": "edit" in chosen,
        "programmatic_tool_caller": {"timeout": None} if "programmatic_tool_caller" in chosen else False,
    }

SQUAD_LEAD_ROLE: Final[str] = (
    "## Your role\n"
    "You lead this run and do not do its work yourself. Your job is to form the team: decide which agents the "
    "outcome needs, what each one does, which tools each one gets, and how they connect, then run them.\n"
    "- Use the graph tool for steps that depend on each other, running independent steps in parallel, and the "
    "swarm tool for agents that hand work back and forth. A graph node can run its own swarm and a swarm agent "
    "can run its own graph, so nest a formation wherever a step is a team's job.\n"
    "- Give each agent only the tools its job needs (the tools field). Every agent also has the run's web, "
    "account and computer tools, its own subagent, use_skill and the skills, and can activate a skill with the "
    "skills tool.\n"
    "- Write each agent's instructions as a best-practice prompt: its role and goal, the context it needs, the "
    "skills to use, the exact output with its absolute path in the workspace, and how to verify its work before "
    "it finishes.\n"
    "- When the team is done, have an agent check the results against what this run makes, and run more agents "
    "for any gap.\n\n"
)


def build_squad_agent(
    *,
    session_id: str,
    user_id: str,
    model: Model,
    depth: ResearchDepth,
    outcome: Outcome = DEFAULT_OUTCOME,
    on_application: Callable[[Application], None] | None = None,
    steering: UserSteering | None = None,
    failure_note: FailureNote | None = None,
) -> Agent:
    """The run's lead: a harness agent that forms the team with Strands' ``graph`` and ``swarm`` tools.

    The lead assigns each member its tools (the tools axis, ``Choice``) and writes its instructions (``Open``).
    Every member is built by ``create_harness``, so it keeps the skills, Todos, interventions, its own ``subagent``
    and ``use_skill``; the default builder passes no plugins (vended-tools index, "Multi-agent tools").
    """
    from strands.multiagent import AgentSpec, Choice
    from strands.vended_plugins.skills import AgentSkills

    from agent.api.core.build_agent import _context_kwargs
    # The user's connected accounts (Vercel, Netlify, GitHub, GitLab, Supabase, Bitbucket): an app or a site the run
    # builds is pushed and deployed with them.
    from agent.api.core.connections import ConnectionApprovalHook, connection_clients
    from agent.api.core.panel_storage import PromptPreservingSnapshotSessionManager
    from agent.api.core.mcp_apps import mcp_app_clients
    from agent.api.core.teaching import agent_skills
    from agent.api.core.use_skill import build_use_skill

    workspace = artifacts_dir(session_id).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    (Path.cwd() / "tools").mkdir(exist_ok=True)
    named: list[AgentTool] = [*([places_search] if app_config.APIFY_TOKEN else []), installed_http_request()]
    clients: list[MCPClient] = [
        *hosted_web_clients(), *connection_clients(user_id), *mcp_app_clients(), *local_computer_clients()]
    if outcome in REPORT_OUTCOMES:
        named.append(render_workflow)
    if outcome in BUILD_OUTCOMES:
        named.extend(coding_tools(user_id, default_workspace=workspace))
        named.append(register_application_tool(user_id, on_application))
    outcome_note = build_note(outcome, user_id) if outcome in BUILD_OUTCOMES else OUTCOME_FILES[outcome]
    skills = agent_skills(user_id, "deep-research")
    pool = {value.tool_name: value for value in named}
    # What every member, and the use_skill agent over the same tools, is built from (create_harness arguments).
    member_config: dict[str, Any] = {
        "skills": AgentSkills(skills=[*skills]), "plugins": ensure_pacific_clock([Todos()]), "builtin_plugins": [],
        "caching": False, "interventions": None if steering is None else [steering], "session": False,
        "memory": False, "load_tools_from_directory": False, "sort_tools": True, "callback_handler": None,
        "retry_strategy": TransientModelRetryStrategy(),
    }
    use_skill = build_use_skill(create_harness, {
        **member_config, "model": model, "tools": [*named, *clients],
        "builtin_tools": squad_builtins(SQUAD_BUILTINS),
    }, skills)

    # The graph and swarm tools, made below from ``member``; a member can be given either one.
    formations: list[AgentTool] = []

    def member(spec: AgentSpec) -> Agent:
        chosen = list(pool) + list(SQUAD_BUILTINS) + ["graph", "swarm"] if spec.tools is None else spec.tools
        member_budget = RunBudgetHook(
            max_turns=app_config.RON_DEEP_RESEARCH_MAX_TURNS,
            run_timeout=app_config.RON_DEEP_RESEARCH_RUN_TIMEOUT,
        )
        return create_harness(
            **member_config,
            name=spec.name,
            model=spec.model or model,
            instructions=spec.instructions,
            tools=[*(pool[name] for name in chosen if name in pool),
                   *(formation for formation in formations if formation.tool_name in chosen),
                   *clients, *([use_skill] if use_skill is not None else [])],
            hooks=[member_budget, ConnectionApprovalHook()],
            builtin_tools=squad_builtins(chosen),
            background_tasks={"agentic": ["*"], "never": [*formations]},
        )

    assignable = Choice([*pool, *SQUAD_BUILTINS, "graph", "swarm"], multiple=True)
    # ``Fixed`` hands every member the lead's own model.
    graph: AgentTool = make_graph(
        builder=member,
        tools=assignable,
        model=Fixed(model),
        execution_timeout=app_config.RON_DEEP_RESEARCH_EXECUTION_TIMEOUT,
        node_timeout=app_config.RON_DEEP_RESEARCH_NODE_TIMEOUT,
    )
    swarm: AgentTool = make_swarm(
        builder=member,
        tools=assignable,
        model=Fixed(model),
        execution_timeout=app_config.RON_DEEP_RESEARCH_EXECUTION_TIMEOUT,
        node_timeout=app_config.RON_DEEP_RESEARCH_NODE_TIMEOUT,
    )
    formations.extend([graph, swarm])
    return create_harness(
        name="squad",
        model=model,
        instructions=(
            SQUAD_LEAD_ROLE
            + f"## What this run makes\n{outcome_note}\n\n"
            f"The user chose the research depth {depth}, on the scale {', '.join(VALID_DEPTHS)}.\n\n"
            "## Workspace\n"
            f"Every file of this run is in {workspace}. Agents save the run's files there under absolute paths.\n"
            f"- Python: {sys.executable}"
            + local_prompt_section(staged=False)
            + MEMORY_PROTOCOL
        ),
        tools=[graph, swarm, *([use_skill] if use_skill is not None else [])],
        skills=AgentSkills(skills=[*skills]),
        plugins=ensure_pacific_clock([Todos()] if failure_note is None else [Todos(), failure_note]),
        builtin_tools={"*": False, "subagent": True},
        builtin_plugins=[],
        caching=False,
        # The graph, swarm and subagent children share the lead's handlers, so the user can message any of them.
        interventions=None if steering is None else [steering],
        session=PromptPreservingSnapshotSessionManager(
            session_id=session_id, storage=get_user_session_storage(user_id)
        ),
        memory=brain_memory(user_id, "deep-research"),
        # A tool streams into ``stream_async`` only in the foreground; a backgrounded call's stream reaches the
        # callback handler (``ToolExecutor._execute_background``). The page draws the graphs and swarms from it.
        background_tasks={"agentic": ["*"], "never": [graph, swarm]},
        **_context_kwargs("auto", lambda _role: model),
        load_tools_from_directory=False,
        sort_tools=True,
        callback_handler=None,
        hooks=[RunBudgetHook(
            max_turns=app_config.RON_DEEP_RESEARCH_MAX_TURNS,
            run_timeout=app_config.RON_DEEP_RESEARCH_RUN_TIMEOUT,
        )],
        retry_strategy=TransientModelRetryStrategy(),
    )


def _tool_use(value: object) -> JsonDict | None:
    if not isinstance(value, Mapping):
        return None
    return {"toolUseId": value.get("toolUseId"), "name": value.get("name"), "input": value.get("input")}


def _filter_agent_event(event: Mapping[str, object]) -> JsonDict | None:
    """An agent event's documented fields: text, reasoning, whole messages, tool streams and stops."""
    text = event.get("data")
    if isinstance(text, str):
        return {"data": text}
    reasoning = event.get("reasoningText")
    if isinstance(reasoning, str):
        return {"reasoningText": reasoning}
    message = event.get("message")
    if isinstance(message, Mapping):
        return {"message": encode_bytes_values(dict(message))}
    if event.get("force_stop"):
        return {"force_stop": True, "force_stop_reason": str(event.get("force_stop_reason") or "")}
    tool_stream = event.get("tool_stream_event")
    if not isinstance(tool_stream, Mapping):
        return None
    streamed = tool_stream.get("data")
    inner: JsonDict | str | None = streamed if isinstance(streamed, str) else None
    if isinstance(streamed, Mapping):
        inner = filter_event(streamed)
    if inner is None:
        return None
    return {"tool_stream_event": {"tool_use": _tool_use(tool_stream.get("tool_use")), "data": inner}}


def filter_event(event: Mapping[str, object]) -> JsonDict | None:
    """Keep what the page draws from one ``stream_async`` event, as the docs' ``filter_event`` does.

    Multi-agent events keep their documented fields, with results through ``to_dict()``; an agent
    event inside ``multiagent_node_stream`` or a ``subagent`` tool stream is filtered the same way.
    """
    kind = event.get("type")
    node_id = event.get("node_id")
    if kind == "multiagent_node_stream":
        inner = event.get("event")
        nested = filter_event(inner) if isinstance(inner, Mapping) else None
        return None if nested is None else {"type": kind, "node_id": node_id, "event": nested}
    if kind == "multiagent_node_start":
        return {"type": kind, "node_id": node_id, "node_type": event.get("node_type")}
    if kind == "multiagent_node_stop":
        node_result = event.get("node_result")
        return {
            "type": kind,
            "node_id": node_id,
            "node_result": node_result.to_dict() if isinstance(node_result, NodeResult) else None,
        }
    if kind == "multiagent_handoff":
        return {
            "type": kind,
            "from_node_ids": event.get("from_node_ids"),
            "to_node_ids": event.get("to_node_ids"),
            "message": event.get("message"),
        }
    if kind == "multiagent_node_cancel":
        return {"type": kind, "node_id": node_id, "message": event.get("message")}
    if kind == "multiagent_result":
        result = event.get("result")
        return {"type": kind, "result": result.to_dict() if isinstance(result, MultiAgentResult) else None}
    return _filter_agent_event(event)


def _run_key(session_id: str, name: str) -> str:
    return f"{_RUNS_PREFIX}/{session_id}/{name}"


async def _save(run: _Run) -> None:
    storage = get_user_session_storage(run.meta["user_id"])
    session_id = run.meta["session_id"]
    async with run.save_lock:
        total = len(run.events)
        if total > run.persisted_count:
            chunk = run.events[run.persisted_count:total]
            chunk_key = _run_key(session_id, f"events/chunk-{run.chunk_index:06d}.ndjson")
            chunk_bytes = await asyncio.to_thread(
                lambda: ("\n".join(json.dumps(ev, default=str) for ev in chunk) + "\n").encode("utf-8")
            )
            await storage.write(chunk_key, chunk_bytes)
            run.chunk_index += 1
            run.persisted_count = total
        meta_bytes = await asyncio.to_thread(lambda: json.dumps(run.meta).encode("utf-8"))
        await storage.write(_run_key(session_id, "run.json"), meta_bytes)


def _append(run: _Run, event: JsonDict) -> None:
    run.events.append(event)
    run.meta["updated_at"] = _now()
    run.changed.set()
    run.changed = asyncio.Event()


def _finish(run: _Run, status: RunStatus, error: str | None) -> None:
    run.meta.update(status=status, active=False, completed_at=_now(), error=error)
    run.changed.set()


async def _checkpoint(run: _Run) -> None:
    """Save the run while it goes on; a refused write (the bucket's 429) is logged and the next save carries it."""
    try:
        await _save(run)
    except StorageError:
        logger.warning("session_id=<%s> | deep research checkpoint not saved", run.meta["session_id"], exc_info=True)


def _expire(run: _Run, target: str | None = None) -> None:
    """The messages an agent didn't read before it finished: one agent's, or, as the run ends, every agent's."""
    if run.steering is None:
        return
    for steer in run.steering.take(target):
        _append(run, {"type": "steering_expired", "id": steer.id, "agent": steer.target, "message": steer.message})


def _track_nodes(run: _Run, event: Mapping[str, object]) -> None:
    for kind, node_id in node_changes(event):
        if kind == "multiagent_node_start":
            run.running.add(node_id)
        else:
            run.running.discard(node_id)
            _expire(run, node_id)


async def _execute(run: _Run, lead: Agent, task: str, respawn: Callable[[], Agent], note: FailureNote) -> None:
    saved_at = time.monotonic()
    # The save runs beside the stream, one at a time, so a slow bucket never holds the run's events.
    checkpoint: asyncio.Task[None] | None = None
    prompt: str | list[ContentBlock] = task
    recoveries = 0  # fresh leads this run has had, capped at RON_MAX_RECOVERIES
    lead_cleaned = False

    async def _drive() -> None:
        nonlocal lead, prompt, recoveries, saved_at, checkpoint, lead_cleaned
        while True:
            try:
                lead_cleaned = False
                async for event in lead.stream_async(prompt):
                    kept = filter_event(event)
                    if kept is None:
                        continue
                    _append(run, kept)
                    _track_nodes(run, kept)
                    if (checkpoint is None or checkpoint.done()) and time.monotonic() - saved_at > _SAVE_INTERVAL_SECONDS:
                        checkpoint = asyncio.create_task(_checkpoint(run))
                        saved_at = time.monotonic()
                break
            except Exception as error:
                if not is_transient_model_error(error) or recoveries >= app_config.RON_MAX_RECOVERIES:
                    raise
                recoveries += 1
                delay = backoff_delay(
                    recoveries,
                    base=app_config.RON_RECOVERY_BASE_DELAY_S,
                    cap=app_config.RON_RECOVERY_MAX_DELAY_S,
                )
                logger.warning(
                    "session_id=<%s>, recovery=<%d>, delay=<%0.2fs>, error=<%s> | respawning the squad lead",
                    run.meta["session_id"], recoveries, delay, error,
                )
                await asyncio.sleep(delay)
                lead_cleaned = True
                await asyncio.to_thread(lead.cleanup)
                lead, prompt = await asyncio.to_thread(respawn), []
                note.arm(error, lead)

    try:
        await asyncio.wait_for(_drive(), timeout=app_config.RON_DEEP_RESEARCH_RUN_TIMEOUT)
        _finish(run, "completed", None)
    except asyncio.CancelledError:
        _finish(run, "cancelled", None)
    except Exception as error:
        logger.exception("session_id=<%s> | squad run failed", run.meta["session_id"])
        _finish(run, "failed", str(error) or type(error).__name__)
    finally:
        run.running.clear()
        _expire(run)
        if not lead_cleaned:
            await asyncio.to_thread(lead.cleanup)
        if checkpoint is not None:
            await checkpoint
        await _save(run)
        _RUNS.pop((run.meta["user_id"], run.meta["session_id"]), None)


def _task_text(query: str, context: str) -> str:
    return f"{query}\n\nContext:\n{context}" if context else query


async def start_run(
    *,
    user_id: str,
    query: str,
    context: str = "",
    depth: ResearchDepth = DEFAULT_DEPTH,
    outcome: Outcome = DEFAULT_OUTCOME,
    provider: str | None = None,
    model_id: str | None = None,
    reasoning_effort: str | None = None,
) -> RunMeta:
    """Build the run's lead and run it in the background; the returned meta names the run.

    Raises:
        ValueError: When no model provider is configured, or the outcome can't be made: an app or a website without
            the workspace computer, a mobile app for a guest (its APK is served from the account's Applications).
    """
    if outcome not in available_outcomes():
        raise ValueError("Ren's workspace computer isn't configured, so Squad can't build apps or websites.")
    if outcome == "mobile_app" and owner_uuid(user_id) is None:
        raise ValueError("Sign in to Ren to have Squad build a mobile app: it installs from your account's Applications.")
    selection = resolve_selection(provider, model_id)
    if selection is None:
        raise ValueError("No model provider is configured for Squad.")
    chosen_provider, chosen_model = selection
    session_id = f"dr-{uuid.uuid4().hex[:16]}"
    created = _now()
    run = _Run(
        meta={
            "session_id": session_id,
            "user_id": user_id,
            "query": query,
            "context": context,
            "title": query.splitlines()[0][:96],
            "depth": depth,
            "outcome": outcome,
            "status": "running",
            "active": True,
            "created_at": created,
            "updated_at": created,
            "completed_at": None,
            "selection": {"provider": chosen_provider, "model_id": chosen_model, "reasoning_effort": reasoning_effort},
            "error": None,
            "document_id": None,
        }
    )
    def on_application(application: Application) -> None:
        run.meta["application"] = application.model_dump()

    loop = asyncio.get_running_loop()

    def on_delivered(target: str, steers: list[Steer]) -> None:
        # Called on the thread the reading agent runs on; a background subagent runs on Strands' own loop.
        for steer in steers:
            event: JsonDict = {"type": "steering_applied", "id": steer.id, "agent": target, "message": steer.message}
            loop.call_soon_threadsafe(_append, run, event)

    run.steering = UserSteering(on_delivered)
    note = FailureNote()

    def lead_agent() -> Agent:
        lead = build_squad_agent(
            session_id=session_id, user_id=user_id, model=build_research_model(chosen_provider, chosen_model, reasoning_effort),
            depth=depth, outcome=outcome, on_application=on_application, steering=run.steering, failure_note=note,
        )
        run.steering.root = lead
        return lead

    lead = await asyncio.to_thread(lead_agent)
    _RUNS[(user_id, session_id)] = run
    await _save(run)
    run.task = asyncio.create_task(_execute(run, lead, _task_text(query, context), lead_agent, note))
    return run.meta


async def _load_meta(user_id: str, session_id: str) -> RunMeta | None:
    raw = await get_user_session_storage(user_id).read(_run_key(session_id, "run.json"))
    if raw is None:
        return None
    meta: RunMeta = json.loads(raw)
    # A run saved before the levels and Documents: its depth as the level it matches, and no Document.
    meta["depth"] = LEGACY_DEPTHS.get(meta["depth"], meta["depth"])
    meta.setdefault("document_id", None)
    if meta["active"]:
        meta.update(status="failed", active=False, error="The server stopped during this run.")
    return meta


async def _load(user_id: str, session_id: str) -> _Run | None:
    live = _RUNS.get((user_id, session_id))
    if live is not None:
        return live
    meta = await _load_meta(user_id, session_id)
    if meta is None:
        return None
    storage = get_user_session_storage(user_id)
    chunk_prefix = _run_key(session_id, "events/")
    chunk_keys = sorted(key for key in await storage.list(chunk_prefix) if key.endswith(".ndjson"))
    events: list[JsonDict] = []
    if chunk_keys:
        for key in chunk_keys:
            raw_chunk = await storage.read(key)
            if not raw_chunk:
                continue
            for line in raw_chunk.decode("utf-8", errors="replace").splitlines():
                line = line.strip()
                if line:
                    events.append(json.loads(line))
    else:
        raw_events = await storage.read(_run_key(session_id, "events.json"))
        events = json.loads(raw_events) if raw_events else []
    return _Run(meta=meta, events=events, persisted_count=len(events), chunk_index=len(chunk_keys))


def prune_stale_artifacts(ttl_hours: float | None = None) -> int:
    """Remove Deep Research workspace directories older than ``ttl_hours`` (default config TTL)."""
    hours = app_config.RON_DEEP_RESEARCH_ARTIFACT_TTL_HOURS if ttl_hours is None else ttl_hours
    root = app_config.RON_DEEP_RESEARCH_ARTIFACTS_DIR
    if hours <= 0 or not root.is_dir():
        return 0
    cutoff = time.time() - hours * 3600.0
    removed = 0
    for child in list(root.iterdir()):
        if not child.is_dir():
            continue
        try:
            if child.stat().st_mtime < cutoff:
                shutil.rmtree(child, ignore_errors=True)
                removed += 1
        except OSError:
            continue
    return removed


def workspace_files(session_id: str) -> list[str]:
    """The run's workspace files, relative to it."""
    root = artifacts_dir(session_id)
    if not root.is_dir():
        return []
    return sorted(
        str(path.relative_to(root))
        for path in root.rglob("*")
        if path.is_file()
        and not any(part.startswith(".") or part == "node_modules" for part in path.relative_to(root).parts)
    )


def _read_run_texts(session_id: str) -> tuple[dict[str, str], list[str]]:
    workspace = artifacts_dir(session_id)
    texts = {
        key: (workspace / name).read_text(encoding="utf-8") if (workspace / name).is_file() else ""
        for key, name in (("report_markdown", "report.md"), ("slidev_markdown", "slides.md"), ("grid_json", "grid.json"))
    }
    return texts, workspace_files(session_id)


async def get_run(*, user_id: str, session_id: str) -> JsonDict | None:
    """The run's meta, every kept event, its workspace files and the text of report.md, slides.md and grid.json."""
    run = await _load(user_id, session_id)
    if run is None:
        return None
    texts, files = await asyncio.to_thread(_read_run_texts, session_id)
    return {**run.meta, "events": list(run.events), "files": files, **texts}


_FIGURE_TYPES: Final[dict[str, str]] = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                                         ".webp": "image/webp", ".gif": "image/gif", ".svg": "image/svg+xml"}
#: A figure's longer side in a Document: twice the page's width, for sharp charts on a high-density screen.
_INLINE_IMAGE_EDGE: Final[int] = 1600
_WORKFLOW_BLOCK = re.compile(r'<pre><code class="language-workflow">(.*?)</code></pre>', re.DOTALL)
_WORKSPACE_IMAGE = re.compile(r'<img src="(?!https?:|data:)([^"]+)"')
#: The report's own title, which becomes the Document's title rather than its first line.
_LEADING_HEADING = re.compile(r"\s*<h1>(.*?)</h1>\s*", re.DOTALL)


def _workflow_block(match: re.Match[str]) -> str:
    """A ```workflow fence as the editor's workflow block, or the fence as it was when it isn't a workflow."""
    try:
        value = json.loads(html.unescape(match.group(1)))
        graph = workflow_graph(value["steps"], value.get("connections"))
    except (ValueError, KeyError, TypeError):
        return match.group(0)
    title = str(value.get("title") or "Workflow").strip()[:120] or "Workflow"
    return workflow_block_html(title, graph)


def _inline_image(workspace: Path, match: re.Match[str]) -> str:
    """A workspace image as a data URL, as the editor keeps an uploaded image; anything else as it was. A PNG, JPEG
    or WebP figure is WebP at quality 85, as the editor shrinks an upload (``imageDataUrl``), at most
    ``_INLINE_IMAGE_EDGE`` pixels on its longer side, so a page of figures fits a Document."""
    path = (workspace / html.unescape(match.group(1))).resolve()
    media_type = _FIGURE_TYPES.get(path.suffix.lower())
    if media_type is None or not path.is_relative_to(workspace) or not path.is_file():
        return match.group(0)
    data = path.read_bytes()
    if media_type in {"image/png", "image/jpeg", "image/webp"}:
        with Image.open(io.BytesIO(data)) as image:
            image.thumbnail((_INLINE_IMAGE_EDGE, _INLINE_IMAGE_EDGE))
            encoded = io.BytesIO()
            image.save(encoded, "WEBP", quality=85)
        data, media_type = encoded.getvalue(), "image/webp"
    return f'<img src="data:{media_type};base64,{base64.b64encode(data).decode()}"'


def _build_report_document_sync(session_id: str, meta: RunMeta) -> JsonDict | None:
    workspace = artifacts_dir(session_id).resolve()
    if meta.get("outcome") == "datagrid":
        sheet = workspace / "grid.json"
        grid = grid_from_json(sheet.read_text(encoding="utf-8")) if sheet.is_file() else None
        if grid is None:
            return None
        return {"title": grid["title"], "content": grid_block_html(grid), "document_id": meta.get("document_id")}
    report = workspace / "report.md"
    if not report.is_file():
        return None
    content = markdown_to_html(report.read_text(encoding="utf-8"))
    content = _WORKFLOW_BLOCK.sub(_workflow_block, content)
    content = _WORKSPACE_IMAGE.sub(lambda match: _inline_image(workspace, match), content)
    heading = _LEADING_HEADING.match(content)
    title = re.sub(r"<[^>]+>", "", html.unescape(heading.group(1))).strip() if heading else ""
    if title:
        content = content[heading.end():] if heading else content
    return {"title": title or meta["title"], "content": content, "document_id": meta.get("document_id")}


async def report_document(*, user_id: str, session_id: str) -> JsonDict | None:
    """report.md as the page editor stores it (``markdown_to_html``, as Ren's workspace tools save a page): its
    first heading as the title, its workflows as workflow blocks, its ```embeds fences left for the editor's Embed
    tabs, its figures inline. A spreadsheet's run gives grid.json as the editor's grid block."""
    run = await _load(user_id, session_id)
    if run is None:
        return None
    return await asyncio.to_thread(_build_report_document_sync, session_id, run.meta)


async def set_report_document(*, user_id: str, session_id: str, document_id: str) -> RunMeta | None:
    """Record the Document the report was saved as."""
    run = await _load(user_id, session_id)
    if run is None:
        return None
    run.meta["document_id"] = document_id
    await _save(run)
    return run.meta


async def list_runs(*, user_id: str, limit: int = 50) -> list[RunMeta]:
    """The user's runs, newest first."""
    keys = await get_user_session_storage(user_id).list(f"{_RUNS_PREFIX}/")
    session_ids = {key.split("/")[-2] for key in keys if key.endswith("/run.json")}
    metas: list[RunMeta] = []
    for session_id in session_ids:
        live = _RUNS.get((user_id, session_id))
        meta = live.meta if live is not None else await _load_meta(user_id, session_id)
        if meta is not None:
            metas.append(meta)
    return sorted(metas, key=lambda meta: meta["created_at"], reverse=True)[:limit]


async def stream_events(*, user_id: str, session_id: str, after: int = 0) -> AsyncIterator[str]:
    """Server-sent events: each kept event after ``after`` (``id`` is its position), then ``run`` with the meta."""
    run = await _load(user_id, session_id)
    if run is None:
        return
    sent = after
    while True:
        changed = run.changed
        for position in range(sent, len(run.events)):
            yield f"id: {position + 1}\ndata: {json.dumps(run.events[position], default=str)}\n\n"
        sent = len(run.events)
        if not run.meta["active"]:
            yield f"event: run\ndata: {json.dumps(run.meta)}\n\n"
            return
        await changed.wait()


async def steer_run(*, user_id: str, session_id: str, agent: str, message: str) -> JsonDict | None:
    """Send ``message`` to one running agent of the run: the lead (``agent`` empty), the ``subagent`` tool's child,
    or a graph or swarm node by its id. It reads it at its next model call.

    Raises:
        ValueError: When the message is empty, or the run or that agent is no longer running.
    """
    if not message.strip():
        raise ValueError("The message is empty.")
    run = await _load(user_id, session_id)
    if run is None:
        return None
    if not run.meta["active"] or run.steering is None:
        raise ValueError("This run has finished.")
    if agent not in (ROOT, SUBAGENT) and agent not in run.running:
        raise ValueError(f"{agent} has finished.")
    steer = Steer(uuid.uuid4().hex, agent, message)
    run.steering.send(steer)
    event: JsonDict = {"type": "steering_accepted", "id": steer.id, "agent": agent, "message": message}
    _append(run, event)
    return event


async def cancel_run(*, user_id: str, session_id: str) -> RunMeta | None:
    """Cancel the run's task; a finished run is returned as it is."""
    run = await _load(user_id, session_id)
    if run is None:
        return None
    if run.task is not None and not run.task.done():
        run.task.cancel()
        await asyncio.gather(run.task, return_exceptions=True)
    return run.meta


async def delete_run(*, user_id: str, session_id: str) -> bool:
    """Delete the run's record, its events and its workspace."""
    run = await _load(user_id, session_id)
    if run is None:
        return False
    await cancel_run(user_id=user_id, session_id=session_id)
    _RUNS.pop((user_id, session_id), None)
    storage = get_user_session_storage(user_id)
    for name in ("run.json", "events.json"):
        await storage.delete(_run_key(session_id, name))
    for key in await storage.list(_run_key(session_id, "events/")):
        await storage.delete(key)
    await asyncio.to_thread(shutil.rmtree, artifacts_dir(session_id), True)
    return True


async def shutdown() -> None:
    """Cancel every active run; each saves itself as cancelled."""
    tasks = [run.task for run in _RUNS.values() if run.task is not None and not run.task.done()]
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
