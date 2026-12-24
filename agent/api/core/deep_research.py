"""Squad's runs: what the user asked for, what the team did, and what it made.

A run is a conversation with its lead (``core/squad.py``) on the panel's own runtime (``core/panel_runtime.py``), under
the run's id: ``/chat`` with ``destination="squad"``. This module keeps the rest of the run in the user's storage: its
record, the events of its teams (``core/formation.py``), and its workspace, whose files (``OUTCOME_FILES``) are what
Oubli shows: report.md as a Document, a Slidev deck under slides/, grid.json as a spreadsheet, an app listed under
Applications, a podcast's episode, a round table's room.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import html
import io
import json
import logging
from pathlib import Path
import re
import shutil
from typing import TYPE_CHECKING, Final, Literal, NotRequired, TypedDict
import uuid

from PIL import Image
from strands.agent.agent_result import AgentResult
from strands.types.exceptions import StorageError

from agent.api.core import config as app_config
from agent.api.core.context_agent import OPENCODE_BUILD, Application
from agent.api.core.formation import JsonDict, is_step_event
from agent.api.core.grid import GRID_JSON, GRID_MARKDOWN, grid_block_html, grid_from_json
from agent.api.core.media_understanding import EMBED_TABS_MARKDOWN, markdown_to_html
from agent.api.core.panel_agent import (
    PROVIDERS,
    ProviderName,
    default_selection,
    infer_provider,
    provider_default_model,
)
from agent.api.core.panel_storage import get_user_session_storage
from agent.api.core.podcast import EPISODE_AUDIO, PODCAST_NOTE
from agent.api.core import rooms
from agent.api.core.render_ui_tool import workflow_block_html, workflow_graph
from agent.api.core.round_table import ROUND_TABLE_NOTE, TABLE_JSON
from agent.rooms.cast import Kind
from agent.api.core.threads import owner_uuid

if TYPE_CHECKING:
    from agent.api.core.panel_runtime import PanelRuntimeManager

logger = logging.getLogger(__name__)

ResearchDepth = Literal["fast", "low", "medium", "high", "xhigh", "max"]
VALID_DEPTHS: Final[tuple[ResearchDepth, ...]] = ("fast", "low", "medium", "high", "xhigh", "max")
DEFAULT_DEPTH: Final[ResearchDepth] = "medium"
#: The levels runs were saved with before these: the lowest, the default and the highest.
LEGACY_DEPTHS: Final[dict[str, ResearchDepth]] = {"standard": "low", "deep": "medium", "exhaustive": "max", "ultra": "max"}
#: ``waiting``: the lead's turn is over and a chosen output isn't made yet; it asked the user something, or told them why.
RunStatus = Literal["running", "waiting", "completed", "failed", "cancelled"]
#: What a Squad run makes, in any combination: a report is a Document; a deck is a Slidev deck beside the report it is
#: written from; a datagrid is a spreadsheet, which opens as a Document too.
Outcome = Literal["report", "deck", "datagrid", "web_app", "website", "mobile_app", "podcast", "round_table"]
VALID_OUTCOMES: Final[tuple[Outcome, ...]] = (
    "report", "deck", "datagrid", "web_app", "website", "mobile_app", "podcast", "round_table")
#: The outcomes OpenCode builds on Oubli's workspace computer, offered only while it is configured.
BUILD_OUTCOMES: Final[frozenset[Outcome]] = frozenset({"web_app", "website", "mobile_app"})
DEFAULT_OUTCOME: Final[Outcome] = "report"

#: The Deep Research skill library, installed by the Skills CLI (``skills-lock.json`` records each source).
DEEP_RESEARCH_SKILLS_DIR: Final[Path] = (
    Path(__file__).resolve().parents[2] / "skills" / "deep-research" / ".agents" / "skills"
)

#: A run's id, which is also its conversation's, starts with this.
RUN_ID_PREFIX: Final[str] = "dr-"
_RUNS_PREFIX: Final[str] = "deep_research/runs"

#: The files Oubli reads from a run's workspace (``get_run``, ``report_document`` and the run page) and their formats.
_REPORT_FILE: Final[str] = (
    "report.md, which Oubli turns into a Document in the user's Squad folder: its first heading is the Document's "
    "title; a chart is an image in figures/, written as ![Caption](figures/<name>.png); a workflow is a ```workflow "
    'fence holding {"title": ..., "steps": [...], "connections": [...]} (`render_workflow` draws one). '
    f"{EMBED_TABS_MARKDOWN} {GRID_MARKDOWN}"
)
#: What each outcome's agent writes, and as what.
OUTCOME_FILES: Final[dict[Outcome, str]] = {
    "report": f"Write {_REPORT_FILE}",
    "deck": "Make the deck a Slidev project in the workspace: slides.md at its root with `routerMode: hash` in its "
    "headmatter, built with `slidev build --out slides --base ./` (Oubli opens slides/index.html) and exported with "
    "`slidev export --output slides.pdf`.",
    "datagrid": f"Write grid.json, the spreadsheet Oubli opens, with Python (`json.dump`) as {GRID_JSON}",
    "podcast": PODCAST_NOTE,
    "round_table": ROUND_TABLE_NOTE,
}
#: The file that is there once an outcome is made (a spreadsheet's is read, and an app is one it registered).
_OUTPUT_FILES: Final[dict[Outcome, str]] = {
    "report": "report.md", "deck": "slides/index.html", "podcast": EPISODE_AUDIO, "round_table": TABLE_JSON,
}

#: What a build outcome has OpenCode make.
BUILD_NOTES: Final[dict[Outcome, str]] = {
    "web_app": "Build a web app: an interactive tool that does what the inquiry asks, for the person who asked, its "
    "features and data grounded in the run's research. It opens in Oubli's browser from Applications.",
    "website": "Build a website: the pages the inquiry asks for, their copy written from the run's research (every "
    "fact as the research states it, its source linked where a fact appears), designed for its subject. It opens in "
    "Oubli's browser from Applications.",
    "mobile_app": "Build an Android app that does what the inquiry asks, its features and data grounded in the run's "
    "research. Register it with the APK's full path: it shows under Applications on Oubli's home on the user's phone, "
    "where a tap installs it.",
}


def unavailable_outcomes() -> dict[Outcome, str]:
    """The outcomes a run can't have now, each with what it needs."""
    missing: dict[Outcome, str] = {}
    if not (app_config.COMPUTER_MCP_URL and app_config.COMPUTER_MCP_TOKEN):
        missing |= dict.fromkeys(sorted(BUILD_OUTCOMES), "Oubli's workspace computer isn't configured.")
    if not app_config.DEEPGRAM_API_KEY:
        missing |= {"podcast": "Needs a Deepgram key.", "round_table": "Needs a Deepgram key."}
    elif not app_config.livekit_configured():
        missing["round_table"] = "Needs a LiveKit account."
    return missing


def available_outcomes() -> tuple[Outcome, ...]:
    """The outcomes a run can have now."""
    missing = unavailable_outcomes()
    return tuple(outcome for outcome in VALID_OUTCOMES if outcome not in missing)


def outcome_note(outcome: Outcome, user_id: str, outcomes: list[Outcome]) -> str:
    """The instructions of the agent that makes ``outcome``. A deck without a report in the run writes its report too.

    A fix goes to the OpenCode session that built it: ``opencode run --continue`` continues the last session of the
    folder it runs in (https://opencode.ai/docs/cli/commands/).
    """
    if outcome == "deck" and "report" not in outcomes:
        return f"Write {_REPORT_FILE}\n{OUTCOME_FILES['deck']}"
    if outcome not in BUILD_OUTCOMES:
        return OUTCOME_FILES[outcome]
    return (
        f"{BUILD_NOTES[outcome]}\n"
        "OpenCode can't read this run's workspace: copy the research it needs into the project folder with "
        "computer_write_file and have the brief point OpenCode at it. computer_read_process_output waits up to 50 s "
        "a call, so keep reading until OpenCode exits. A fix goes to the session that built it: the same command in "
        "the project folder with --continue before the message, which says exactly what fails.\n"
        + OPENCODE_BUILD.replace("{user_id}", user_id)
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
    #: The first of ``outcomes``, for an app that shows one; missing on a run saved before outcomes, which made a report.
    outcome: NotRequired[Outcome]
    outcomes: list[Outcome]
    status: RunStatus
    active: bool
    created_at: str
    updated_at: str
    completed_at: str | None
    selection: Selection
    error: str | None
    document_id: str | None
    #: The spreadsheet's Document, in a run that makes a report too.
    sheet_document_id: NotRequired[str]
    #: The addresses of the Oubli users invited to the run's round table and screening.
    guests: NotRequired[list[str]]
    #: The app a build outcome listed under Applications (``Application``), by outcome, once it has; ``application`` is
    #: the latest one, for an app that shows one.
    applications: dict[str, JsonDict]
    application: NotRequired[JsonDict]


@dataclass
class Run:
    meta: RunMeta
    events: list[JsonDict] = field(default_factory=list)
    changed: asyncio.Event = field(default_factory=asyncio.Event)
    saving: asyncio.Task[None] | None = None
    #: The approvals its agents wait for, by id.
    approvals: dict[str, asyncio.Future[str]] = field(default_factory=dict)


_RUNS: dict[tuple[str, str], Run] = {}
_RUNTIME: PanelRuntimeManager | None = None
_CLOSING: bool = False


def bind_runtime(manager: PanelRuntimeManager | None) -> None:
    """The panel's runtime, which every lead runs on."""
    global _RUNTIME, _CLOSING
    _RUNTIME, _CLOSING = manager, False


def _runtime() -> PanelRuntimeManager:
    if _RUNTIME is None:
        raise RuntimeError("Panel runtime has not started")
    return _RUNTIME


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _provider_name(value: str | None) -> ProviderName | None:
    return next((name for name in PROVIDERS if name == value), None)


def resolve_selection(provider: str | None = None, model_id: str | None = None) -> tuple[ProviderName, str] | None:
    """The run's provider and model: the request's, then ``RON_DEEP_RESEARCH_*``, then Oubli's default."""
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


def _run_key(session_id: str, name: str) -> str:
    return f"{_RUNS_PREFIX}/{session_id}/{name}"


async def _save(run: Run) -> None:
    storage = get_user_session_storage(run.meta["user_id"])
    session_id = run.meta["session_id"]
    await storage.write(_run_key(session_id, "events.json"), json.dumps(run.events, default=str).encode())
    await storage.write(_run_key(session_id, "run.json"), json.dumps(run.meta).encode())


def _announce(run: Run) -> None:
    run.meta["updated_at"] = _now()
    run.changed.set()
    run.changed = asyncio.Event()


async def _checkpoint(run: Run) -> None:
    """Save the run while it goes on; a refused write (the bucket's 429) is logged and the next save carries it."""
    try:
        await _save(run)
    except StorageError:
        logger.warning("session_id=<%s> | squad checkpoint not saved", run.meta["session_id"], exc_info=True)


def record_event(run: Run, event: JsonDict) -> None:
    """Keep one event of a team, as the lead's tool stream carries it."""
    run.events.append(event)
    _announce(run)
    # Saved when an agent of the team starts or ends. The save runs beside the team, one at a time, so a slow bucket
    # never holds the run's events.
    if is_step_event(event) and (run.saving is None or run.saving.done()):
        run.saving = asyncio.create_task(_checkpoint(run))


async def ask(run: Run, prompt: str) -> str:
    """Show ``prompt`` on the run's page and return the user's answer: what Strands' ``HumanInTheLoop`` takes as ``ask``
    ("Custom UI Callback", https://strandsagents.com/docs/user-guide/sdk/agents/interventions/human-in-the-loop/)."""
    approval_id = uuid.uuid4().hex
    answer = run.approvals[approval_id] = asyncio.get_running_loop().create_future()
    record_event(run, {"type": "approval_asked", "id": approval_id, "prompt": prompt})
    try:
        return await answer
    finally:
        del run.approvals[approval_id]
        record_event(run, {"type": "approval_closed", "id": approval_id})


def made(run: Run, outcome: Outcome) -> bool:
    """True once the output exists."""
    workspace = artifacts_dir(run.meta["session_id"])
    if outcome in BUILD_OUTCOMES:
        return outcome in run.meta["applications"]
    if outcome == "datagrid":
        sheet = workspace / "grid.json"
        return sheet.is_file() and grid_from_json(sheet.read_text(encoding="utf-8")) is not None
    return (workspace / _OUTPUT_FILES[outcome]).is_file()


def missing_outcomes(run: Run) -> list[Outcome]:
    return [outcome for outcome in run.meta["outcomes"] if not made(run, outcome)]


def add_outcome(run: Run, outcome: Outcome) -> None:
    """The user asked the lead for one more output."""
    if outcome not in run.meta["outcomes"]:
        run.meta["outcomes"].append(outcome)
        _announce(run)


def keep_application(run: Run, outcome: Outcome, application: Application) -> None:
    run.meta["applications"][outcome] = application.model_dump()
    run.meta["application"] = application.model_dump()
    _announce(run)


def lead_started(run: Run) -> None:
    run.meta.update(status="running", active=True, completed_at=None, error=None)
    _announce(run)


async def lead_stopped(run: Run, result: AgentResult | None) -> None:
    """The lead's turn is over. Without a result it failed and the runtime is starting a fresh lead; while the server
    stops, the run stays running and continues after the restart."""
    if result is None or _CLOSING:
        return
    status: RunStatus = "completed"
    if result.stop_reason == "cancelled":
        status = "cancelled"
    elif result.stop_reason == "interrupt" or missing_outcomes(run):
        status = "waiting"
    await finish(run, status)


async def finish(run: Run, status: RunStatus, error: str | None = None) -> None:
    run.meta.update(status=status, active=False, completed_at=_now(), error=error)
    _announce(run)
    if run.saving is not None:
        await run.saving
    await _save(run)


def kept_run_id(user_id: str, session_id: str) -> str:
    """The run that keeps the podcast and round table another agent's session (Vibe's) makes."""
    return f"{RUN_ID_PREFIX}{hashlib.sha256(f'{user_id}/{session_id}'.encode()).hexdigest()[:16]}"


async def keep_made(*, user_id: str, session_id: str, outcome: Outcome, title: str) -> None:
    """Keep what another agent made in run ``session_id``'s workspace as a finished run, which Squad's page plays and
    holds the live room for. Its rooms speak on Squad's model (``resolve_selection``)."""
    run = await load_run(user_id, session_id)
    if run is None:
        selection = resolve_selection()
        if selection is None:
            raise ValueError("No model provider is configured for Squad.")
        created = _now()
        run = _RUNS.setdefault((user_id, session_id), Run(meta={
            "session_id": session_id, "user_id": user_id, "query": title, "context": "", "title": title,
            "depth": DEFAULT_DEPTH, "outcome": outcome, "outcomes": [outcome], "applications": {}, "status": "completed",
            "active": False, "created_at": created, "updated_at": created, "completed_at": created,
            "selection": {"provider": selection[0], "model_id": selection[1], "reasoning_effort": None},
            "error": None, "document_id": None,
        }))
    add_outcome(run, outcome)
    await finish(run, "completed")


def lead_selection(run: Run) -> dict[str, str | None]:
    """What the run's conversation is pinned to (``SessionRun.selection``)."""
    chosen = run.meta["selection"]
    return {"destination": "squad", "provider": chosen["provider"], "model_id": chosen["model_id"],
            "reasoning_effort": chosen["reasoning_effort"]}


def _task_text(query: str, context: str) -> str:
    return f"{query}\n\nContext:\n{context}" if context else query


async def start_run(
    *,
    user_id: str,
    query: str,
    context: str = "",
    depth: ResearchDepth = DEFAULT_DEPTH,
    outcomes: list[Outcome] | None = None,
    provider: str | None = None,
    model_id: str | None = None,
    reasoning_effort: str | None = None,
) -> RunMeta:
    """Start the run's conversation with its lead in the background; the returned meta names the run.

    Raises:
        ValueError: When no model provider is configured, or an outcome can't be made: one ``unavailable_outcomes``
            names, or a mobile app for a guest (its APK is served from the account's Applications).
    """
    from agent.api.endpoints.chat import RuntimeOptions

    chosen: list[Outcome] = list(dict.fromkeys(outcomes or [DEFAULT_OUTCOME]))
    for outcome, reason in unavailable_outcomes().items():
        if outcome in chosen:
            raise ValueError(f"Squad can't make {outcome} now. {reason}")
    if "mobile_app" in chosen and owner_uuid(user_id) is None:
        raise ValueError("Sign in to Oubli to have Squad build a mobile app: it installs from your account's Applications.")
    selection = resolve_selection(provider, model_id)
    if selection is None:
        raise ValueError("No model provider is configured for Squad.")
    chosen_provider, chosen_model = selection
    session_id = f"{RUN_ID_PREFIX}{uuid.uuid4().hex[:16]}"
    created = _now()
    run = Run(
        meta={
            "session_id": session_id,
            "user_id": user_id,
            "query": query,
            "context": context,
            "title": query.splitlines()[0],
            "depth": depth,
            "outcome": chosen[0],
            "outcomes": chosen,
            "applications": {},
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
    _RUNS[(user_id, session_id)] = run
    await _save(run)
    await _runtime().start(
        user_id, session_id, _task_text(query, context),
        selection=lead_selection(run),
        options=RuntimeOptions().model_dump(),
    )
    return run.meta


async def _load(user_id: str, session_id: str) -> Run | None:
    """The run as it was saved, without its events."""
    raw = await get_user_session_storage(user_id).read(_run_key(session_id, "run.json"))
    if raw is None:
        return None
    saved = json.loads(raw)
    saved.pop("team", None)  # A run saved while Squad kept its unfinished team.
    meta: RunMeta = saved
    # A run saved before the levels and Documents: its depth as the level it matches, and no Document.
    meta["depth"] = LEGACY_DEPTHS.get(meta["depth"], meta["depth"])
    meta.setdefault("document_id", None)
    if "outcomes" not in meta:
        # A run from before its lead was a conversation: one outcome, and nothing continues it after a restart.
        outcome = meta.get("outcome", DEFAULT_OUTCOME)
        application = meta.get("application")
        meta["outcomes"], meta["applications"] = [outcome], {} if application is None else {outcome: application}
        if meta["active"]:
            meta.update(status="failed", active=False, error="The server stopped during this run.")
    return Run(meta=meta)


async def load_run(user_id: str, session_id: str) -> Run | None:
    """The run, as every reader and its lead share it. One the server stopped in continues."""
    live = _RUNS.get((user_id, session_id))
    if live is None:
        saved = await _load(user_id, session_id)
        if saved is None:
            return None
        events = await get_user_session_storage(user_id).read(_run_key(session_id, "events.json"))
        saved.events = json.loads(events) if events else []
        live = _RUNS.setdefault((user_id, session_id), saved)
        if live.meta["active"]:
            session = await _runtime().get(user_id, session_id)
            if session is None or not session.active:
                await finish(live, "waiting" if missing_outcomes(live) else "completed")
    return live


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


async def get_run(*, user_id: str, session_id: str) -> JsonDict | None:
    """The run's meta, every kept event, its workspace files and the text of report.md, slides.md and grid.json."""
    run = await load_run(user_id, session_id)
    if run is None:
        return None
    workspace = artifacts_dir(session_id)
    texts = {
        key: (workspace / name).read_text(encoding="utf-8") if (workspace / name).is_file() else ""
        for key, name in (("report_markdown", "report.md"), ("slidev_markdown", "slides.md"), ("grid_json", "grid.json"))
    }
    return {**run.meta, "events": list(run.events), "files": workspace_files(session_id), **texts}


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
    title = str(value.get("title") or "Workflow").strip() or "Workflow"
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


async def report_document(*, user_id: str, session_id: str, sheet: bool = False) -> JsonDict | None:
    """report.md as the page editor stores it (``markdown_to_html``, as Oubli's workspace tools save a page): its
    first heading as the title, its workflows as workflow blocks, its ```embeds fences left for the editor's Embed
    tabs, its figures inline. With ``sheet``, or in a run without a report, grid.json as the editor's grid block."""
    run = await load_run(user_id, session_id)
    if run is None:
        return None
    workspace = artifacts_dir(session_id).resolve()
    report = workspace / "report.md"
    if sheet or not report.is_file():
        path = workspace / "grid.json"
        grid = grid_from_json(path.read_text(encoding="utf-8")) if path.is_file() else None
        if grid is None:
            return None
        return {"title": grid["title"], "content": grid_block_html(grid), "document_id": _document_id(run, sheet=True)}
    content = markdown_to_html(report.read_text(encoding="utf-8"))
    content = _WORKFLOW_BLOCK.sub(_workflow_block, content)
    content = _WORKSPACE_IMAGE.sub(lambda match: _inline_image(workspace, match), content)
    heading = _LEADING_HEADING.match(content)
    title = re.sub(r"<[^>]+>", "", html.unescape(heading.group(1))).strip() if heading else ""
    if title:
        content = content[heading.end():] if heading else content
    return {"title": title or run.meta["title"], "content": content, "document_id": _document_id(run, sheet=False)}


def _document_id(run: Run, *, sheet: bool) -> str | None:
    """The Document one output was saved as. A run of a spreadsheet alone keeps it where its app reads it."""
    return run.meta.get("sheet_document_id") if sheet and "report" in run.meta["outcomes"] else run.meta["document_id"]


async def set_report_document(
    *, user_id: str, session_id: str, document_id: str, sheet: bool = False,
) -> RunMeta | None:
    """Record the Document the report, or with ``sheet`` the spreadsheet, was saved as."""
    run = await load_run(user_id, session_id)
    if run is None:
        return None
    if sheet and "report" in run.meta["outcomes"]:
        run.meta["sheet_document_id"] = document_id
    else:
        run.meta["document_id"] = document_id
    await _save(run)
    return run.meta


async def join_room(*, user_id: str, session_id: str, kind: Kind, identity: str, name: str) -> rooms.RoomPass | None:
    """A pass to a run's live room; None without the run, its episode or its table."""
    run = await load_run(user_id, session_id)
    if run is None:
        return None
    selection = run.meta["selection"]
    chosen = resolve_selection(selection["provider"], selection["model_id"])
    if chosen is None:
        raise ValueError("No model provider is configured for Squad.")
    return rooms.join(session_id=session_id, workspace=artifacts_dir(session_id), kind=kind, identity=identity, name=name,
                      provider=chosen[0], model_id=chosen[1], reasoning_effort=selection["reasoning_effort"])


async def set_guest(*, user_id: str, session_id: str, email: str, invited_by: str | None) -> RunMeta | None:
    """Invite an Oubli user to the run's rooms by email, or with no ``invited_by`` take the invitation back."""
    run = await load_run(user_id, session_id)
    if run is None:
        return None
    guests = [guest for guest in run.meta.get("guests", []) if guest != email]
    if invited_by is None:
        await rooms.uninvite(email, session_id)
    else:
        await rooms.invite(email, {"session_id": session_id, "owner": user_id, "invited_by": invited_by,
                                   "title": run.meta["title"]})
        guests.append(email)
    run.meta["guests"] = guests
    _announce(run)
    await _save(run)
    return run.meta


async def list_runs(*, user_id: str) -> list[RunMeta]:
    """The user's runs, newest first."""
    keys = await get_user_session_storage(user_id).list(f"{_RUNS_PREFIX}/")
    session_ids = {key.split("/")[-2] for key in keys if key.endswith("/run.json")}
    metas: list[RunMeta] = []
    for session_id in session_ids:
        run = _RUNS.get((user_id, session_id)) or await _load(user_id, session_id)
        if run is not None and run.meta["active"]:
            run = await load_run(user_id, session_id)
        if run is not None:
            metas.append(run.meta)
    return sorted(metas, key=lambda meta: meta["created_at"], reverse=True)


async def stream_events(*, user_id: str, session_id: str, after: int = 0) -> AsyncIterator[str]:
    """Server-sent events: each kept event after ``after`` (``id`` is its position), then ``run`` with the meta."""
    run = await load_run(user_id, session_id)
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
    """Send ``message`` to one running agent of the run: the lead (``agent`` empty) or an agent of its team by its name.
    It reads it at its next model call.

    Raises:
        ValueError: When the message is empty, or that agent is no longer running.
    """
    from agent.api.core.panel_runtime import RuntimeConflict

    if not message.strip():
        raise ValueError("The message is empty.")
    if await load_run(user_id, session_id) is None:
        return None
    try:
        record = await _runtime().steer(user_id, session_id, message, agent=agent or None)
    except (KeyError, RuntimeConflict) as error:
        raise ValueError(f"{agent or 'The lead'} has finished.") from error
    return {"type": "steering_accepted", "id": str(record["id"]), "agent": agent, "message": message}


async def answer_approval(*, user_id: str, session_id: str, approval_id: str, response: str) -> bool:
    """Give an agent the user's answer; False without the run."""
    run = await load_run(user_id, session_id)
    if run is None:
        return False
    answer = run.approvals.get(approval_id)
    if answer is None:
        # The server stopped while the agent waited: the agent that goes on asks again.
        record_event(run, {"type": "approval_closed", "id": approval_id})
    elif not answer.done():
        answer.set_result(response)
    return True


async def cancel_run(*, user_id: str, session_id: str) -> RunMeta | None:
    """Stop the run's lead and its team; a run that isn't running is returned as it is."""
    run = await load_run(user_id, session_id)
    if run is None:
        return None
    session = await _runtime().get(user_id, session_id)
    if session is not None and session.active:
        await _runtime().cancel(user_id, session_id)
        # A graph or a swarm has no cancel of its own: stopping the lead's task stops the steps it runs.
        if session.task is not None:
            # A task cancelled before its first step would end without the runtime's own cleanup.
            await asyncio.sleep(0)
            session.task.cancel()
        await session.wait()
    if run.meta["active"]:
        await finish(run, "cancelled")
    return run.meta


async def delete_run(*, user_id: str, session_id: str) -> bool:
    """Delete the run's record, its events and its workspace."""
    run = await load_run(user_id, session_id)
    if run is None:
        return False
    await cancel_run(user_id=user_id, session_id=session_id)
    for guest in run.meta.get("guests", []):
        await rooms.uninvite(guest, session_id)
    _RUNS.pop((user_id, session_id), None)
    storage = get_user_session_storage(user_id)
    for name in ("run.json", "events.json"):
        await storage.delete(_run_key(session_id, name))
    shutil.rmtree(artifacts_dir(session_id), ignore_errors=True)
    return True


async def shutdown() -> None:
    """Save every running run as it stands; the panel's runtime stops their leads next, and they continue after a
    restart."""
    global _CLOSING
    _CLOSING = True
    await asyncio.gather(*(_checkpoint(run) for run in _RUNS.values() if run.meta["active"]))
