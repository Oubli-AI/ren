"""Server-owned panel sessions on Strands 1.56.0 (one process / event loop).

Integration contract
--------------------
``await manager.start(user_id, session_id, message=None, action="message",
interrupt_responses=None, *, factory=None, selection=None, options=None)`` returns
the long-lived ``SessionRun``. ``action`` is ``message``, ``resume`` (checkpoint),
or ``interrupt``. ``get(..., factory=...)`` restores without invoking the model.
``steer(..., message, steering_id=None, agent=None)``, ``cancel(...)``, ``snapshot(...)`` and
``shutdown()`` are async. Unknown GETs return None; other unknown operations raise
KeyError. Busy/configuration conflicts raise RuntimeConflict (HTTP 409).

The async factory is called with keyword arguments ``user_id``, ``session_id``,
``selection``, ``options``, ``runtime_options`` and returns an Agent. Pass all
runtime_options to Agent; merge their hooks/plugins with application hooks/plugins.
They include agent_id, SnapshotSessionManager, callback_handler, hooks and plugins.
The factory must offload synchronous Agent construction (e.g. asyncio.to_thread).
Selection/options must be JSON configuration, not credentials or live SDK objects.
They are immutable for a session; omitted values reuse stored configuration.

SessionRun.events(after=sequence, run_id=...) yields JSON event envelopes;
SessionRun.sse(...) yields SSE strings with session-wide numeric ids. Disconnecting
either iterator NEVER cancels execution. Capture run_id immediately after start.
SessionRun.wait() shields the server task. History is bounded; ReplayOverflow must
be mapped to a resync/error response, never silently ignored. Snapshot messages
are stable PRE-RUN messages while active; replay from snapshot['replay_after'].
If the pre-run cursor expired, snapshot returns canonical completed SDK messages,
history_incomplete=True, replay_status="gap", and replay_after=latest. In-flight
text is explicitly unavailable; attach at that cursor and refresh on completion.
The normal snapshot also carries the pending run input. On completion fetch a fresh
snapshot for canonical SDK history (including GoalLoop/structured output).

Durability uses immutable *native* snapshots plus an application journal pointing
to the committed snapshot. Live deltas/replay are MEMORY ONLY between lifecycle,
steering, pause and final journal commits. Tokens never wait for storage I/O.
The session manager saves the native snapshot_latest after every message
(save_latest_on="message"), so a run a restart interrupted continues, in the same run, on a fresh
agent that restores it; no tool is replayed (an unanswered toolUse gets the SDK's
"Tool was interrupted." result). No failure leaves a session unusable.
InMemoryStorage is process-local; choose durable panel_storage for restart support.
No cross-process writer locking is provided; run one manager-owning API worker.

Keep native background_tasks.wait_for_completion=True. GoalLoop with
preserve_context=False and checkpoint/interrupt workflows is unsupported; its
history rollback happens before pause hooks. Runtime hooks use priority 200:
application resume/retry/result-transform hooks must use a lower priority.
Steering is Strands' Guide intervention (user_steering): a message reaches the agent it names, the root or a
running child, at that agent's next model call. A message to the idle root starts a run with it as the input;
one to a paused root waits for its next model call; a child's message expires when the run ends first.
A model or provider failure the native retry strategy gave up on (a timeout included), or a
context-window overflow the conversation manager could not reduce, is recovered inside the same
run, every time, until the run finishes or is cancelled: the old instance is saved as the
session's latest snapshot, the factory builds a fresh agent on the same SnapshotSessionManager
(which restores it), and the run continues with [] and no error event. Nothing is added to the
conversation or the model input; after an overflow the request context is shortened to
RECOVERY_CONTEXT_SHARE of the model's window.
Finishing-phase arrivals are admitted after the native stream exits. Root model
deltas/retries carry cycle (native cycle ID) and model_attempt (1-based per cycle).
Retry identifies the discarded attempt; attempt is the next attempt number.
"""

from __future__ import annotations

import asyncio
import copy
import hashlib
import json
import logging
import threading
import uuid
from collections import Counter, deque
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import aclosing, suppress
from typing import Any, Protocol

import grpc
import grpc.aio
import httpx
from strands import Agent
from strands.agent.agent_result import AgentResult
from strands.hooks.events import (
    AfterInvocationEvent, AfterModelCallEvent, AfterToolCallEvent, BeforeModelCallEvent,
)
from strands.hooks.registry import HookRegistry
from strands.multiagent.base import MultiAgentResult, NodeResult
from strands.storage import Storage
from strands.types.exceptions import ContextWindowOverflowException
from strands.vended_plugins.context_injector import ContextInjector, InjectionContext

from strands.session import SnapshotSessionManager

from .failure_note import FailureNote
from .mcp_apps import connected_mcp_apps
from .panel_storage import get_user_session_storage, thread_agent_id
from .panel_tools import serializable_event
from .user_steering import FIXER_NAME, ROOT, SUBAGENT, Steer, UserSteering, node_changes

STEERING_STATE_KEY = "panel.runtime.steering"
_HOOK_ORDER = 200
_BACKGROUND_STATE = "strands.background_tasks"
_ACTIVE = {"starting", "running", "finishing"}
_DURABLE_EVENTS = {"run_started", "steering_accepted", "steering_applied", "steering_expired", "checkpoint", "interrupt", "run_finished", "error",
                   "tool_repair_proposed", "tool_repair_investigating", "tool_repair_approval", "tool_repair_ready"}
_SSE_STATUS = {"failed": "error", "starting": "running", "finishing": "running"}
_DELTA_SKIP_KEYS = frozenset({
    "multiagent_node_stream", "tool_stream_event", "tool_interrupt_event",
    "current_tool_use", "tool_result", "message", "event_loop_throttled_delay", "result",
})
#: Strands copies the agent's whole invocation state (its messages, system prompt and every tool's spec) onto the events
#: that carry one of these keys (``prepare`` in strands/types/_events.py).
_STATE_EVENTS = frozenset({"init_event_loop", "delta", "event_loop_throttled_delay"})
#: What such an event says itself (https://strandsagents.com/docs/user-guide/concepts/streaming/).
_STATE_EVENT_FIELDS = ("type", "data", "reasoningText", "current_tool_use", "citation", "delta", "event_loop_throttled_delay")
_LOGGER = logging.getLogger(__name__)

#: Name of the runtime's ContextInjector. The SDK stores the block it writes in the latest user
#: message (``injected`` with this ``source``) and never writes that message again, also after a
#: session restore (strands.vended_plugins.context_injector.plugin.ContextInjector).
REQUEST_CONTEXT_INJECTOR = "ron:request-context"

#: Share of the model's context window the per-request reference context may use after an overflow.
RECOVERY_CONTEXT_SHARE = 0.25


def is_model_timeout(error: BaseException | None) -> bool:
    """True when a provider call failed on a timeout: TimeoutError, an httpx timeout, or gRPC
    DEADLINE_EXCEEDED (xai_sdk), anywhere on the exception's cause/context chain."""
    seen: set[int] = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        if isinstance(error, (TimeoutError, httpx.TimeoutException)) or (
                isinstance(error, (grpc.Call, grpc.aio.AioRpcError))
                and error.code() == grpc.StatusCode.DEADLINE_EXCEEDED):
            return True
        error = error.__cause__ or error.__context__
    return False


class RuntimeConflict(RuntimeError):
    """An invocation is reserved, or configuration/action conflicts with state."""


class ReplayOverflow(RuntimeError):
    """The requested cursor was evicted; callers must explicitly resynchronize."""

    def __init__(self, after: int, earliest: int, latest: int) -> None:
        self.after, self.earliest, self.latest = after, earliest, latest
        super().__init__(f"Replay cursor {after} expired; retained sequences {earliest}..{latest}")


class AgentFactory(Protocol):
    def __call__(
        self, *, user_id: str, session_id: str, selection: dict[str, Any],
        options: dict[str, Any], runtime_options: dict[str, Any],
    ) -> Awaitable[Agent]: ...


def _config(value: Mapping[str, Any] | None) -> dict[str, Any]:
    # Deliberately reject non-JSON construction objects instead of persisting opaque tags.
    return json.loads(json.dumps(dict(value or {}), allow_nan=False))


def _wire(value: Any) -> Any:
    """Explicitly retain AgentResult extras missing from SDK to_dict(), without the metrics' traces: each holds a whole
    message (strands/telemetry/metrics.py ``Trace.message``), so together they are the conversation once more."""
    if isinstance(value, AgentResult):
        metrics = value.metrics.get_summary()
        metrics.pop("traces")
        return {
            **serializable_event(value),
            "metrics": serializable_event(metrics),
            "interrupts": serializable_event(value.interrupts or []),
            "structured_output": serializable_event(value.structured_output),
        }
    if isinstance(value, NodeResult):
        return {**serializable_event(value), "result": _wire(value.result)}
    if isinstance(value, MultiAgentResult):
        return {**serializable_event(value), "results": _wire(value.results)}
    if isinstance(value, Mapping):
        return {str(key): _wire(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_wire(item) for item in value]
    return serializable_event(value)


def _without_state(event: Any) -> Any:
    """A tool's stream event without its agent's invocation state, however deep it is nested, as Strands' docs filter
    events before they are serialized (Event Serialization, same page)."""
    if not isinstance(event, Mapping):
        return event
    if _STATE_EVENTS & event.keys():
        return {key: event[key] for key in _STATE_EVENT_FIELDS if key in event}
    if isinstance(event.get("tool_stream_event"), Mapping):
        stream = event["tool_stream_event"]
        return {**event, "tool_stream_event": {**stream, "data": _without_state(stream.get("data"))}}
    if isinstance(event.get("event"), Mapping):
        return {**event, "event": _without_state(event["event"])}
    return event


class SessionRun:
    """One user/session's agent, latest run, replay journal and lifecycle owner.

    Construct through PanelRuntimeManager. Public readable fields: session_id,
    user_id, run_id, status, sequence, agent, selection, options, task.
    """

    def __init__(
        self, user_id: str, session_id: str, storage: Storage, *, history_limit: int,
        history_bytes: int, factory: AgentFactory | None,
    ) -> None:
        self.user_id, self.session_id = user_id, session_id
        self.storage = storage
        self.session_manager = SnapshotSessionManager(session_id, storage=storage)
        self.agent_id = thread_agent_id(user_id)
        self.key = f"panel-runtime/{hashlib.sha256(session_id.encode()).hexdigest()}.json"
        self.factory = factory
        self.selection: dict[str, Any] = {}
        self.options: dict[str, Any] = {}
        self.agent: Agent | None = None
        #: The agent's build under way: started when the chat opens (``prepare``) or by its first run, which joins it.
        self._startup: asyncio.Task[None] | None = None
        #: What ``agent`` was built with (``_config``).
        self._built_for: str | None = None
        #: Voice conversations begun and ended in this chat (``PanelRuntimeManager.spoken``).
        self._spoken = 0
        self.task: asyncio.Task[None] | None = None
        self.run_id: str | None = None
        self.status = "idle"
        self.sequence = 0
        self.replay_after = 0
        self.messages: list[dict[str, Any]] = []
        self.input: Any = None
        # Per-run reference data (e.g. browser context). Injected ephemerally into
        # the model input by the native ContextInjector; NEVER journaled, persisted, or
        # written to agent.messages/state, so it never surfaces in the UI.
        self.request_context: str | None = None
        self.checkpoint: Any = None
        self.interrupts: list[Any] = []
        self.result: Any = None
        self.error: Any = None
        self.snapshot_id: str | None = None
        self.steering: list[dict[str, Any]] = []
        # Delivers each steering message to the agent it names (the root or a running child) at that agent's next
        # model call; one instance for the session, so it outlives a respawned agent.
        self._user_steering = UserSteering(self._steering_delivered)
        # Tells each fresh instance why the one before it stopped; one instance for the session, like steering.
        self._failure_note = FailureNote()
        self.recovery_required = False
        self._history: deque[dict[str, Any]] = deque()
        self._encoded_history: deque[str] = deque()
        self._event_sizes: deque[int] = deque()
        self._retained_bytes = 0
        self._history_limit, self._history_bytes = history_limit, history_bytes
        self._lock = asyncio.Lock()
        self._changed = asyncio.Event()
        self._sse_subscribers: set[asyncio.Queue[tuple[int, str, str | None, str] | None]] = set()
        self._persist_task: asyncio.Task[None] | None = None
        self._pending_persist: dict[str, Any] | None = None
        self._loop = asyncio.get_running_loop()
        self._thread = threading.get_ident()
        self._cancel = threading.Event()
        self._closed = False
        self._callback_closed = False
        self._callback_lock = threading.Lock()
        self._callback_tasks: set[asyncio.Task[None]] = set()
        self._results: dict[tuple[tuple[str, ...], str], Any] = {}
        self._inputs: dict[tuple[tuple[str, ...], str], Any] = {}
        self._tool_names: dict[tuple[tuple[str, ...], str], str] = {}
        self._background_results: dict[str, Any] = {}
        self._attempt = 0
        self._cycle: str | None = None
        self._model_attempt = 0
        self._retried: tuple[str, None] | tuple[str | None, int] | None = None
        # Tool ids enter _tools_in_flight at their (deduplicated) input event and leave at
        # AfterToolCallEvent, so a respawn can close the calls it cut off.
        self._tools_in_flight: set[str] = set()
        # The children a message can name while they run: the subagent tool's calls and the graph or swarm nodes
        # (multiagent_node_start / multiagent_node_stop). A child's unread messages expire when it stops.
        self._subagents: set[str] = set()
        self._repairs: set[str] = set()  # revisions whose fixer is running (a child the user can message)
        self._nodes: Counter[str] = Counter()
        # In-run recovery: how many fresh agents this run has had (logged and journaled).
        self.recoveries = 0
        # What continues the run: its input, or [] once that input is in the saved conversation.
        self._run_input: Any = None
        # A previous process stopped during this session's run; the next access continues it.
        self._interrupted = False

    @property
    def active(self) -> bool:
        return self.task is not None and not self.task.done()

    def register_hooks(self, registry: HookRegistry, **_: Any) -> None:
        registry.add_callback(AfterToolCallEvent, self._after_tool, order=_HOOK_ORDER)
        registry.add_callback(BeforeModelCallEvent, self._before_model, order=_HOOK_ORDER)
        registry.add_callback(AfterModelCallEvent, self._after_model, order=_HOOK_ORDER)
        registry.add_callback(AfterInvocationEvent, self._after_invocation, order=_HOOK_ORDER)

    def _runtime_options(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "session_manager": self.session_manager,
            # Native per-call context: the browser context on each user turn, and why the last instance stopped on a
            # fresh instance's first model call.
            "plugins": [ContextInjector(self._render_context, trigger="userTurn", name=REQUEST_CONTEXT_INJECTOR),
                        self._failure_note],
            "interventions": [self._user_steering],
            "hooks": [self],
            "callback_handler": self._callback,
        }

    def _metadata(self) -> dict[str, Any]:
        # json.dumps does not mutate inputs; shallow copy of the event deque avoids copy.deepcopy overhead.
        return {name: getattr(self, name) for name in (
            "selection", "options", "run_id", "status", "sequence", "replay_after",
            "messages", "input", "checkpoint", "interrupts", "result", "snapshot_id",
            "steering", "recovery_required", "error", "recoveries",
        )} | {"version": 1, "events": list(self._history)}

    def _schedule_persist_locked(self) -> None:
        """Capture a shallow metadata snapshot and serialize/write asynchronously without blocking streaming."""
        self._pending_persist = self._metadata()
        if self._persist_task is None or self._persist_task.done():
            self._persist_task = self._loop.create_task(self._run_persist())
            self._persist_task.add_done_callback(lambda done: None if done.cancelled() else done.exception())

    async def _run_persist(self) -> None:
        while self._pending_persist is not None:
            snapshot = self._pending_persist
            self._pending_persist = None
            try:
                payload = json.dumps(snapshot, ensure_ascii=False).encode()
                await self.storage.write(self.key, payload)
            except Exception:
                _LOGGER.exception("session_id=<%s> | background journal persist failed", self.session_id)

    async def _flush_persist(self) -> None:
        task = self._persist_task
        if task is not None and not task.done():
            await asyncio.shield(task)

    async def _persist(self) -> None:
        """Immediate journal write (used on shutdown/explicit flush)."""
        payload = json.dumps(self._metadata(), ensure_ascii=False).encode()
        self._pending_persist = None
        await self.storage.write(self.key, payload)

    async def _load(self) -> bool:
        data = await self.storage.read(self.key)
        if data is None:
            return False
        metadata = json.loads(data)
        if metadata.get("version") != 1:
            raise ValueError("Unsupported panel runtime journal version")
        for name in self._metadata().keys() - {"version", "events"}:
            if name in metadata:
                setattr(self, name, metadata[name])
        for record in self.steering:
            if record["status"] != "queued":
                continue
            if record.get("agent", ROOT) == ROOT:
                self._user_steering.send(Steer(record["id"], ROOT, record["message"]))
            else:
                # The agent it named ran in the previous process.
                record["status"] = "expired"
        self._history = deque(metadata.get("events") or ())
        self._encoded_history = deque(self._format_sse_frame(event) for event in self._history)
        self._event_sizes = deque(len(frame.encode("utf-8")) for frame in self._encoded_history)
        self._retained_bytes = sum(self._event_sizes)
        if self.status in _ACTIVE or self.recovery_required:
            # The native snapshot_latest is ahead of any earlier immutable snapshot:
            # the next agent restores it natively on construction.
            self._interrupted = self.status in _ACTIVE
            self.recovery_required = False
            self.snapshot_id = None
        return True

    async def _resume_interrupted(self) -> None:
        """Continue, in the same run, the invocation a previous process stopped in."""
        self._interrupted = False
        self.recoveries += 1
        self._reserve(self.input, restart=True)

    def _config(self) -> str:
        """What this session's agent is built from: its model, its options, the MCP App servers connected now and the voice
        conversations so far. An agent takes its tools and its history when it is built, so one built before God's Eye
        View was up, or before voice saved what was said, is built again, from the same Strands session, at the next
        message or when the chat is opened again."""
        return json.dumps([self.selection, self.options, connected_mcp_apps(), self._spoken], sort_keys=True, default=str)

    async def ensure_agent(self, *, restore_checkpoint: bool = True) -> None:
        """Have this session's agent, joining the build already under way when the chat's opening started it."""
        while True:
            if self.agent is not None and self._built_for != self._config():
                # Opened with another model or options than the chat was then sent with, or before a server it lacks was up.
                agent, self.agent = self.agent, None
                await self._dispose(agent)
            if self.agent is not None:
                return
            if self._startup is None or self._startup.done():
                self._startup = asyncio.create_task(self._start_agent(restore_checkpoint=restore_checkpoint))
            # The build outlives a cancelled caller, so its agent is there for the next message.
            await asyncio.shield(self._startup)

    async def prepare(self) -> None:
        """Start building the agent, and connecting its tools, as the chat opens, so its first message goes straight to
        the model. A failed build is only logged here: the first message builds again and shows its reason."""
        if self.active:
            return
        if self.agent is not None and self._built_for != self._config():
            agent, self.agent = self.agent, None
            await self._dispose(agent)
        if self.agent is None and (self._startup is None or self._startup.done()):
            self._startup = asyncio.create_task(self._start_agent(restore_checkpoint=True))
            self._startup.add_done_callback(self._prepared)

    def _prepared(self, task: asyncio.Task[None]) -> None:
        if not task.cancelled() and task.exception() is not None:
            _LOGGER.warning("session_id=<%s>, error=<%s> | building the agent as the chat opened failed",
                            self.session_id, task.exception())

    async def _start_agent(self, *, restore_checkpoint: bool) -> None:
        if self.factory is None:
            raise RuntimeConflict("Restoring this session requires an async agent factory")
        config = self._config()
        agent = await self.factory(
            user_id=self.user_id, session_id=self.session_id,
            selection=copy.deepcopy(self.selection), options=copy.deepcopy(self.options),
            runtime_options=self._runtime_options(),
        )
        if not isinstance(agent, Agent):
            raise TypeError("Panel factory must return a native strands.Agent")
        self.agent, self._built_for = agent, config
        self._user_steering.root = agent
        if agent.agent_id != self.agent_id:
            raise ValueError("Factory must pass runtime_options['agent_id'] to Agent")
        if restore_checkpoint and self.snapshot_id is not None:
            if not await self.session_manager.restore_snapshot(agent, snapshot_id=self.snapshot_id):
                raise RuntimeError("Committed native snapshot is missing")
        # The journal also persists steering accepted since the last native snapshot.
        agent.state.set(STEERING_STATE_KEY, self.steering)
        self.messages = _wire(agent.messages)

    async def _respawn(self, kind: str, error: Any) -> None:
        """Continue this run on a fresh agent from the same factory and the same session.

        The old instance is saved as ``snapshot_latest``; the new one restores it on
        construction (same ``agent_id`` and ``SnapshotSessionManager``), so it carries the same
        conversation manager, offloader and ContextInjector. After a restart there is no old
        instance and the new one restores the ``snapshot_latest`` the session manager saved after
        the last message. ``_run_input`` becomes ``[]`` once the run's input is in the restored
        conversation (the SDK then closes a toolUse that was never answered with "Tool was
        interrupted."). The pre-run immutable snapshot and the pre-run ``messages`` stay put.
        """
        if kind != "restart":
            self.recoveries += 1
        _LOGGER.warning("session_id=<%s>, kind=<%s>, recovery=<%d>, error=<%s> | respawning the agent on "
                        "the same session", self.session_id, kind, self.recoveries, error)
        # Silent: the renderer drops the failed attempt's partial text without showing a retry.
        await self._model_retry(kind, silent=True)
        for tool_id in sorted(self._tools_in_flight):
            await self._tool_result({"toolUseId": tool_id, "status": "error",
                                     "content": [{"text": "Tool was interrupted."}]}, ())
        self._tools_in_flight.clear()
        old = self.agent
        if old is not None:
            with suppress(Exception):
                await asyncio.to_thread(old.cancel, cancel_background_tasks=True)
        self.agent, pre_run = None, self.messages
        if old is not None:
            try:
                old.state.set(STEERING_STATE_KEY, self.steering)
                await self.session_manager.save_snapshot(old, is_latest=True)
            except Exception:
                _LOGGER.exception("session_id=<%s> | saving the old instance failed; continuing from the last "
                                  "saved message", self.session_id)
            await self._dispose(old)
        await self.ensure_agent(restore_checkpoint=False)
        assert self.agent is not None
        if self.messages != pre_run:
            self._run_input = []
        self.messages = pre_run
        if kind == "overflow" and self.request_context:
            self.request_context = await self._fit_request_context(self.agent.model, self.request_context)
            self._drop_injected_request_context(self.agent)

    @staticmethod
    def _drop_injected_request_context(agent: Agent) -> None:
        """Let the ContextInjector render again for the fresh instance's first model call.

        The restored conversation's unanswered latest user message still holds the block the failed
        attempt's injector wrote, and the SDK never writes a message that already has one, so the
        fresh call would resend the whole window again after an overflow. Only this injector's block is removed, only from that last message.
        """
        if not agent.messages or agent.messages[-1]["role"] != "user":
            return
        latest = agent.messages[-1]
        content = [block for block in latest["content"]
                   if not ("injected" in block and block["injected"].get("source") == REQUEST_CONTEXT_INJECTOR)]
        if len(content) != len(latest["content"]):
            agent.messages[-1] = {**latest, "content": content}

    @staticmethod
    async def _dispose(agent: Agent) -> None:
        """Memory flush and cleanup of an instance this session no longer uses."""
        if agent.memory_manager is not None:
            with suppress(Exception):
                await agent.memory_manager.flush()
        with suppress(Exception):
            await asyncio.to_thread(agent.cleanup)

    @staticmethod
    async def _fit_request_context(model: Any, text: str) -> str:
        """Shorten the per-request context to RECOVERY_CONTEXT_SHARE of the model's real window."""
        used = model.estimate_utilization(await model.count_tokens([{"role": "user", "content": [{"text": text}]}]))
        if used <= RECOVERY_CONTEXT_SHARE:
            return text
        return text[:int(len(text) * RECOVERY_CONTEXT_SHARE / used)] + "\n[reference context shortened to fit]"

    @staticmethod
    def _format_sse_frame(event: Mapping[str, Any]) -> str:
        wire = {**event, "status": _SSE_STATUS.get(event["status"], event["status"])} if "status" in event else event
        return f"id: {event['sequence']}\ndata: {json.dumps(wire, ensure_ascii=False)}\n\n"

    async def _emit(self, event_type: str, *, node_path: tuple[str, ...] = (), **payload: Any) -> dict[str, Any]:
        async with self._lock:
            return await self._emit_locked(event_type, node_path=node_path, **payload)

    async def _emit_delta(self, event_type: str, data: Any, node_path: tuple[str, ...] = ()) -> None:
        """Fast path for high-frequency text/reasoning deltas: skips recursive _wire() and double copies."""
        text = data if isinstance(data, str) else _wire(data)
        async with self._lock:
            self.sequence += 1
            seq = self.sequence
            event: dict[str, Any] = {
                "version": 1,
                "sequence": seq,
                "session_id": self.session_id,
                "run_id": self.run_id,
                "type": event_type,
                "node_path": list(node_path),
                "data": text,
            }
            if not node_path:
                event["cycle"] = self._cycle
                event["model_attempt"] = self._model_attempt
            frame = f"id: {seq}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"
            size = len(frame.encode("utf-8"))
            self._history.append(event)
            self._encoded_history.append(frame)
            self._event_sizes.append(size)
            self._retained_bytes += size
            while self._history and (len(self._history) > self._history_limit or self._retained_bytes > self._history_bytes):
                self._history.popleft()
                self._encoded_history.popleft()
                self._retained_bytes -= self._event_sizes.popleft()
            if self._sse_subscribers:
                item = (seq, event_type, self.run_id, frame)
                for queue in tuple(self._sse_subscribers):
                    queue.put_nowait(item)
            self._changed.set()

    async def _emit_locked(self, event_type: str, *, node_path: tuple[str, ...] = (), **payload: Any) -> dict[str, Any]:
        if event_type == "error" and not node_path:
            self.error = _wire(payload.get("error"))
        self.sequence += 1
        seq = self.sequence
        event = {"version": 1, "sequence": seq, "session_id": self.session_id,
                 "run_id": self.run_id, "type": event_type, "node_path": list(node_path), **_wire(payload)}
        frame = self._format_sse_frame(event)
        size = len(frame.encode("utf-8"))
        self._history.append(event)
        self._encoded_history.append(frame)
        self._event_sizes.append(size)
        self._retained_bytes += size
        # Even a single oversized event can be evicted. Consumers get overflow,
        # rather than a truncated result that looks like a successful replay.
        while self._history and (len(self._history) > self._history_limit or self._retained_bytes > self._history_bytes):
            self._history.popleft()
            self._encoded_history.popleft()
            self._retained_bytes -= self._event_sizes.popleft()
        if self._sse_subscribers:
            item = (seq, event_type, self.run_id, frame)
            for queue in tuple(self._sse_subscribers):
                queue.put_nowait(item)
        if event_type in _DURABLE_EVENTS:
            self._schedule_persist_locked()
        self._changed.set()
        return event

    def validate_cursor(self, after: int) -> None:
        """Synchronously validate a replay cursor before HTTP response headers are sent."""
        self._check_cursor(after)

    def _check_cursor(self, after: int) -> None:
        earliest = self._history[0]["sequence"] if self._history else self.sequence + 1
        if after < earliest - 1:
            raise ReplayOverflow(after, earliest, self.sequence)
        if after > self.sequence:
            # A cursor past the latest saved sequence (a restart lost the unsaved tail): the client resyncs.
            raise ReplayOverflow(after, earliest, self.sequence)
        if after < 0:
            raise ValueError("Replay cursor must not be negative")

    def _slice_start(self, after: int) -> int:
        if not self._history:
            return 0
        earliest = self._history[0]["sequence"]
        return max(0, after - earliest + 1)

    async def events(self, after: int = 0, *, run_id: str | None = None) -> AsyncIterator[dict[str, Any]]:
        """Replay then follow; optionally stop at the selected run's terminal event."""
        from itertools import islice

        while True:
            async with self._lock:
                self._check_cursor(after)
                start = self._slice_start(after)
                batch = [copy.deepcopy(event) for event in islice(self._history, start, None)]
                ended = not self.active
                self._changed.clear()
            for event in batch:
                after = event["sequence"]
                yield event
                if event["type"] == "run_finished" and (run_id is None or event["run_id"] == run_id):
                    return
            if ended:
                return
            await self._changed.wait()

    async def sse(self, after: int = 0, *, run_id: str | None = None) -> AsyncIterator[str]:
        """Direct push SSE stream: zero per-token lock contention, zero deep-copies, zero double JSON encoding."""
        from itertools import islice

        queue: asyncio.Queue[tuple[int, str, str | None, str] | None] | None = None
        async with self._lock:
            self._check_cursor(after)
            start = self._slice_start(after)
            missed = [
                (event["sequence"], event["type"], event["run_id"], frame)
                for event, frame in zip(
                    islice(self._history, start, None),
                    islice(self._encoded_history, start, None),
                )
            ]
            already_terminal = any(
                ev_type == "run_finished" and (run_id is None or ev_run_id == run_id)
                for _, ev_type, ev_run_id, _ in missed
            )
            if not already_terminal and self.active:
                queue = asyncio.Queue()
                self._sse_subscribers.add(queue)
        try:
            for seq, ev_type, ev_run_id, frame in missed:
                after = seq
                yield frame
                if ev_type == "run_finished" and (run_id is None or ev_run_id == run_id):
                    return
            if queue is None:
                return
            while True:
                item = await queue.get()
                if item is None:
                    return
                seq, ev_type, ev_run_id, frame = item
                if seq <= after:
                    continue
                after = seq
                yield frame
                if ev_type == "run_finished" and (run_id is None or ev_run_id == run_id):
                    return
        finally:
            if queue is not None:
                self._sse_subscribers.discard(queue)

    async def wait(self) -> None:
        # Follow separately admitted idle-steering work, never drive SDK cycles.
        while self.task is not None:
            task = self.task
            await asyncio.shield(task)
            if self.task is task:
                break
        await self._flush_persist()

    async def snapshot(self) -> dict[str, Any]:
        async with self._lock:
            replaying = self.active and self.status in _ACTIVE
            cursor = self.replay_after if replaying else self.sequence
            incomplete = False
            messages = self.messages
            try:
                self._check_cursor(cursor)
            except ReplayOverflow:
                incomplete = True
                cursor = self.sequence
                # No await between reading native messages and pairing the cursor.
                # These are completed messages, NOT a projection of in-flight text.
                messages = _wire(self.agent.messages) if self.agent is not None else self.messages
            try:
                from agent.api.core.mcp_apps import enrich_snapshot_messages
                enriched = enrich_snapshot_messages(copy.deepcopy(messages))
            except ImportError:
                enriched = copy.deepcopy(messages)

            return {"version": 1, "session_id": self.session_id, "run_id": self.run_id,
                    "configuration_locked": self.run_id is not None,
                    "status": self.status, "active": self.active, "sequence": self.sequence,
                    "replay_after": cursor, "messages": enriched,
                    "history_incomplete": incomplete, "replay_status": "gap" if incomplete else "complete",
                    "input": copy.deepcopy(self.input) if replaying and not incomplete else None,
                    "checkpoint": copy.deepcopy(self.checkpoint), "interrupts": copy.deepcopy(self.interrupts),
                    "steering": copy.deepcopy(self.steering), "selection": copy.deepcopy(self.selection),
                    "options": copy.deepcopy(self.options), "result": copy.deepcopy(self.result),
                    "recovery_required": self.recovery_required, "error": copy.deepcopy(self.error)}

    async def _render_context(self, context: InjectionContext) -> str | None:
        """``ContextInjector`` render: the browser context for this model call.

        Runs after BeforeModel hooks/interrupt gates and the complete tool batch; the SDK folds
        the text into this call's input only (never agent.messages, the session or the journal).
        """
        if self._cancel.is_set():
            return None
        async with self._lock:
            return self.request_context or None

    def _before_model(self, event: BeforeModelCallEvent) -> None:
        cycle = str(event.invocation_state["event_loop_cycle_id"])
        self._model_attempt = self._model_attempt + 1 if cycle == self._cycle else 1
        self._cycle = cycle

    def _model_scope(self) -> dict[str, Any]:
        return {"cycle": self._cycle, "model_attempt": self._model_attempt}

    async def _model_retry(self, reason: Any, **extra: Any) -> None:
        scope = (self._cycle, self._model_attempt)
        if self._retried == scope:
            return
        self._retried = scope
        await self._emit("retry", attempt=self._model_attempt + 1, reason=reason, **self._model_scope(), **extra)

    async def _after_model(self, event: AfterModelCallEvent) -> None:
        if event.retry:
            # A hook that recovered an overflow is invisible like a respawn.
            await self._model_retry(_wire(event.exception) or "model hook retry",
                                    silent=isinstance(event.exception, ContextWindowOverflowException))

    async def _after_invocation(self, event: AfterInvocationEvent) -> None:
        result = event.result
        if result is None or result.stop_reason not in ("end_turn", "stop_sequence") or self._cancel.is_set():
            # GoalLoop can set resume even for a pause; its resume text must not bypass a checkpoint/interrupt.
            event.resume = None

    def _steering_delivered(self, target: str, steers: list[Steer]) -> None:
        """``UserSteering``'s report that an agent read its messages, from whichever thread that agent runs on."""
        ids = [steer.id for steer in steers]
        if threading.get_ident() == self._thread:
            self._track(self._mark_steering(ids, "applied"))
        else:
            asyncio.run_coroutine_threadsafe(self._mark_steering(ids, "applied"), self._loop)

    def _track(self, coroutine: Awaitable[None]) -> None:
        task = asyncio.ensure_future(coroutine)
        self._callback_tasks.add(task)
        task.add_done_callback(self._callback_tasks.discard)

    async def _mark_steering(self, ids: list[str], status: str) -> None:
        async with self._lock:
            await self._mark_steering_locked(ids, status)

    async def _mark_steering_locked(self, ids: list[str], status: str) -> None:
        for record in self.steering:
            if record["id"] not in ids or record["status"] != "queued":
                continue
            record["status"] = status
            record[f"{status}_run_id"] = self.run_id
            event = {"id": record["id"], "message": record["message"], "agent": record.get("agent", ROOT)}
            await self._emit_locked(f"steering_{status}", **event)
        if self.agent is not None:
            self.agent.state.set(STEERING_STATE_KEY, self.steering)

    async def _drain_callbacks(self) -> None:
        await asyncio.sleep(0)
        while self._callback_tasks:
            await asyncio.gather(*tuple(self._callback_tasks))

    async def _after_tool(self, event: AfterToolCallEvent) -> None:
        self._tools_in_flight.discard(str(event.tool_use.get("toolUseId", "")))
        self.recoveries = 0
        payload = {"tool_result": _wire(event.result), "tool_use": _wire(event.tool_use), "retry": event.retry}
        background = self._background_id(event.tool_use["toolUseId"])
        if threading.get_ident() != self._thread:
            future = asyncio.run_coroutine_threadsafe(self._tool_completion(payload, background=background), self._loop)
            await asyncio.wrap_future(future)
        else:
            await self._tool_completion(payload, background=background)

    def _background_id(self, tool_use_id: str | None) -> str | None:
        if self.agent is not None and tool_use_id:
            for task in self.agent.state.get(_BACKGROUND_STATE) or []:
                if task["tool_use_id"] == tool_use_id:
                    return task["task_id"]
        return None

    async def _tool_completion(self, payload: dict[str, Any], *, background: str | None = None) -> None:
        if payload["retry"]:
            self._attempt += 1
            await self._emit("retry", attempt=self._attempt, reason="tool hook retry", id=payload["tool_use"]["toolUseId"])
        elif background:
            if self._background_results.get(background) == payload:
                return
            self._background_results[background] = payload
            await self._emit("background_event", task_id=background, event=payload)
        else:
            await self._tool_result(payload["tool_result"], (), name=payload["tool_use"]["name"])
        if not payload["retry"] and payload["tool_use"]["name"] == SUBAGENT:
            self._subagents.discard(str(payload["tool_use"]["toolUseId"]))
            if not self._subagents:
                await self._mark_steering([steer.id for steer in self._user_steering.take(SUBAGENT)], "expired")

    def _callback(self, **event: Any) -> None:
        # Both foreground tool tasks and background tasks can run on this loop.
        # Accept streams from native _BackgroundTasks.
        stream = event.get("tool_stream_event")
        if not isinstance(stream, Mapping):
            return
        tool_use = stream.get("tool_use") if isinstance(stream.get("tool_use"), Mapping) else {}
        background_id = self._background_id(tool_use.get("toolUseId"))
        if background_id is None:
            return
        # Whitelist the stream envelope: invocation_state also contains host
        # messages, system_prompt, request_state, model and other private data.
        data = _without_state(stream.get("data"))
        if data == {}:
            return
        payload = {"task_id": background_id, "tool_stream_event": _wire({**stream, "data": data})}
        with self._callback_lock:
            if not self._callback_closed:
                self._loop.call_soon_threadsafe(self._enqueue_callback, payload)

    def _enqueue_callback(self, event: dict[str, Any]) -> None:
        task = self._loop.create_task(self._background_event(event))
        self._callback_tasks.add(task)
        task.add_done_callback(self._callback_tasks.discard)
        task.add_done_callback(lambda done: None if done.cancelled() else done.exception())

    async def _background_event(self, event: dict[str, Any]) -> None:
        await self._emit("background_event", event=event)
        for kind, node_id in node_changes(event):
            await self._track_node(kind, node_id)

    def _repair_fields(self, result: Mapping[str, Any]) -> dict[str, Any]:
        return {"tool": result.get("tool_name"), "rev": result.get("revision"), "repair_kind": result.get("repair_kind"),
                "status": result.get("status"), "summary": result.get("summary", ""), "diff": result.get("diff", ""),
                "demonstrations": result.get("demonstrations", []), "sandbox": result.get("sandbox"),
                "route": result.get("route"), "approval_token": result.get("approval_token"),
                "applied": result.get("applied"), "declined": result.get("declined")}

    async def repair_event(self, payload: Mapping[str, Any]) -> None:
        """Repair-service callback for the originating session.

        ``investigating`` -> ``tool_repair_investigating``; the fixer's A2A task events (``a2a``) render as the
        ChainOfThought "Repair" under the synthetic tool-use id ``repair:<revision>``; ``approval``
        -> ``tool_repair_approval`` (the verified artifact, the parked interrupt, the approval
        token); ``ready`` -> ``tool_repair_ready`` (terminal: applied / declined / failed / blocked
        / cancelled / needs_maintainer / not_reproducible).
        """
        revision = str(payload.get("revision", ""))
        tool_use = {"toolUseId": f"repair:{revision}", "name": "repair", "input": {"tool": payload.get("tool_name")}}
        if "approval" in payload or "ready" in payload:
            self._repairs.discard(revision)
            if not self._repairs:
                await self._mark_steering([steer.id for steer in self._user_steering.take(FIXER_NAME)], "expired")
        else:
            self._repairs.add(revision)
        if "investigating" in payload:
            info = dict(payload["investigating"])
            await self._tool_input(tool_use, ())
            await self._emit("tool_repair_investigating", tool=payload.get("tool_name"), rev=revision,
                             kind=info.get("kind"), count=info.get("count"), exception_class=info.get("exception_class"),
                             context_id=info.get("context_id"))
            return
        if "approval" in payload:
            result = dict(payload["approval"])
            await self._emit("tool_repair_approval", **self._repair_fields(result))
            return
        if "ready" in payload:
            result = dict(payload["ready"])
            ok = result.get("status") in ("verified", "active") or result.get("applied")
            await self._tool_result({"toolUseId": tool_use["toolUseId"], "status": "success" if ok else "error",
                                     "content": [{"json": _wire(result)}]}, (), name="repair")
            await self._emit("tool_repair_ready", **self._repair_fields(result))
            return
        if "a2a" in payload:
            # The fixer's A2A task progress (status/artifact text) renders in the Repair chain.
            await self._tool_input(tool_use, ())
            await self._emit("tool_progress", id=tool_use["toolUseId"], name="repair", data=payload["a2a"])
            return
        if "event" in payload:
            await self._tool_input(tool_use, ())
            await self._translate({"tool_stream_event": {"tool_use": tool_use, "data": payload["event"]}})

    async def _tool_result(self, result: dict[str, Any], path: tuple[str, ...], *, name: str | None = None) -> None:
        tool_id = result.get("toolUseId", "")
        key = (path, tool_id)
        payload = _wire(result)
        if self._results.get(key) == payload:
            return
        self._results[key] = payload
        resolved_name = name or self._tool_names.get(key)
        extra: dict[str, Any] = {}
        if "structuredContent" in result and result["structuredContent"] is not None:
            extra["structured_content"] = result["structuredContent"]
        if isinstance(result.get("metadata"), Mapping) and result["metadata"]:
            extra["metadata"] = result["metadata"]
        try:
            from agent.api.core.mcp_apps import describe_tool_app
            mcp_app = describe_tool_app(resolved_name, result.get("structuredContent"))
        except ImportError:
            mcp_app = None
        if mcp_app is not None:
            extra["mcp_app"] = mcp_app
        await self._emit("tool_result", node_path=path, id=tool_id, name=resolved_name,
                         status=result.get("status", "success"), content=result.get("content", []), **extra)

    async def _tool_input(self, use: dict[str, Any], path: tuple[str, ...]) -> None:
        key = (path, use.get("toolUseId", ""))
        payload = _wire(use)
        if self._inputs.get(key) == payload:
            return
        self._inputs[key] = payload
        if isinstance(use.get("name"), str) and use["name"]:
            self._tool_names[key] = use["name"]
        self._tools_in_flight.add(str(use.get("toolUseId", "")))
        if not path and use.get("name") == SUBAGENT:
            self._subagents.add(str(use.get("toolUseId", "")))
        await self._emit("tool_input", node_path=path, id=key[1], name=use.get("name", ""), input=use.get("input", {}))

    async def _translate(self, event: Mapping[str, Any], path: tuple[str, ...] = ()) -> None:
        # Fast path for the 99% streaming case: plain text or reasoning token delta.
        kind = event.get("type", "")
        if not kind and not (_DELTA_SKIP_KEYS & event.keys()):
            has_data = "data" in event
            has_reasoning = event.get("reasoningText") is not None
            if has_data and not has_reasoning:
                await self._emit_delta("text_delta", event["data"], path)
                return
            if has_reasoning and not has_data:
                await self._emit_delta("reasoning_delta", event["reasoningText"], path)
                return
        if kind == "multiagent_node_stream":
            await self._translate(event["event"], (*path, str(event["node_id"])))
            return
        if "tool_stream_event" in event:
            stream = event["tool_stream_event"]
            use, data = stream["tool_use"], stream.get("data")
            if not path and self._background_id(use["toolUseId"]):
                # Callback is the authoritative channel for native background
                # progress; never mirror it into the foreground tool stream.
                return
            child_path = (*path, str(use["toolUseId"]))
            if isinstance(data, Mapping) and (any(key in data for key in (
                "event", "tool_stream_event", "current_tool_use", "message", "result", "delta",
                "tool_result", "tool_interrupt_event",
            )) or str(data.get("type", "")).startswith("multiagent_")):
                await self._translate(data, child_path)
            else:
                await self._emit("tool_progress", node_path=path, id=use["toolUseId"], name=use["name"], data=data)
            return
        if str(kind).startswith("multiagent_"):
            await self._emit("node_event", node_path=path, event=event)
            await self._track_node(kind, str(event.get("node_id", "")))
            return
        if "tool_interrupt_event" in event:
            interrupt = event["tool_interrupt_event"]
            # The root AgentResult supplies the canonical complete interrupt set.
            # Nested interrupts still need a node-scoped envelope of their own.
            if path:
                await self._emit("interrupt", node_path=path, interrupts=interrupt["interrupts"],
                                 id=interrupt["tool_use"]["toolUseId"])
        # Strands' CitationStreamEvent ({"citation": Citation}, strands types/_events.py) and the raw MetadataEvent
        # each model call ends with ({"event": {"metadata": ...}}, types/streaming.py), as they are. A provider's
        # server-side tool calls ride in that metadata (strands_xai xAIModel ``serverToolCalls``: id, name, arguments).
        if "citation" in event:
            await self._emit("citation", node_path=path, citation=event["citation"])
        raw = event.get("event")
        if isinstance(raw, Mapping) and isinstance(raw.get("metadata"), Mapping):
            await self._emit("metadata", node_path=path, metadata=raw["metadata"])
        # Why a model call failed for good (ForceStopEvent), in the exception's words: the runtime starts over, and the apps say why.
        if event.get("force_stop"):
            await self._emit("force_stop", node_path=path, force_stop_reason=event["force_stop_reason"])
        # Raw provider chunks under 'event' duplicate SDK data/reasoningText.
        if "data" in event:
            await self._emit("text_delta", node_path=path, data=event["data"], **(self._model_scope() if not path else {}))
        if event.get("reasoningText") is not None:
            await self._emit("reasoning_delta", node_path=path, data=event["reasoningText"], **(self._model_scope() if not path else {}))
        if "current_tool_use" in event:
            await self._tool_input(event["current_tool_use"], path)
        if "tool_result" in event:
            await self._tool_result(event["tool_result"], path)
        msg = event.get("message", {})
        for block in (msg.get("content", []) if isinstance(msg, Mapping) else []):
            if "toolResult" in block:
                await self._tool_result(block["toolResult"], path)
            if "toolUse" in block:
                await self._tool_input(block["toolUse"], path)
        if "event_loop_throttled_delay" in event:
            if not path:
                # SDK emits this AFTER AfterModelCallEvent for the same attempt.
                await self._model_retry("throttled", delay=event["event_loop_throttled_delay"])
            else:
                await self._emit("retry", node_path=path, reason="throttled", delay=event["event_loop_throttled_delay"])
        if path and "result" in event:
            await self._emit("node_event", node_path=path, event={"result": _wire(event["result"])})

    async def _stream(self, prompt: Any) -> AgentResult | None:
        assert self.agent is not None
        final = None
        async with aclosing(self.agent.stream_async(prompt, cancel_signal=self._cancel)) as stream:
            async for event in stream:
                if isinstance(event.get("result"), AgentResult):
                    final = event["result"]
                await self._translate(event)
        return final

    def _can_recover(self) -> bool:
        return not self._cancel.is_set() and self.factory is not None

    def _answered(self) -> bool:
        """The restored conversation already ends with the assistant's answer to this run."""
        assert self.agent is not None
        last = self.agent.messages[-1] if self.agent.messages else None
        return (self._run_input == [] and last is not None and last["role"] == "assistant"
                and not any("toolUse" in block for block in last["content"]))

    async def _run_attempt(self, recovery: tuple[str, Any] | None) -> AgentResult | None:
        """One attempt: the respawn a recovery asks for, then the native stream."""
        if recovery is not None:
            await self._respawn(*recovery)
            if self._answered():
                return None
            self._failure_note.arm(recovery[1], self.agent)
        return await self._stream(self._run_input)

    async def _execute(self, restart: bool = False) -> None:
        try:
            recovery: tuple[str, Any] | None = None
            if restart:
                recovery = ("restart", "The server restarted while the previous attempt was running.")
                async with self._lock:
                    self.status = "running"
            else:
                await self.ensure_agent()
                assert self.agent is not None
                async with self._lock:
                    self.messages = _wire(self.agent.messages)
                    self.status = "running"
                    await self._emit_locked("run_started", model_id=self.selection.get("model_id"), provider=self.selection.get("provider"))
            final = None
            # A kept failure carries no traceback: its frames hold the agent it stopped, and the failure before that one.
            while not self._cancel.is_set():
                try:
                    # Its own task: steering callbacks the stream schedules settle only then
                    # (test_native_checkpoint_restart_resume_and_queued_steering hangs without it).
                    final = await asyncio.create_task(self._run_attempt(recovery))
                    break
                except ContextWindowOverflowException as overflow:
                    # The SDK already ran the conversation manager's reduce_context and retried.
                    if not self._can_recover():
                        raise
                    recovery = ("overflow", overflow.with_traceback(None))
                except Exception as failure:
                    # Any model or provider failure, after the native retry strategy's attempts, gets a fresh agent.
                    if not self._can_recover():
                        raise
                    recovery = ("timeout" if is_model_timeout(failure) else "error", failure.with_traceback(None))
            async with self._lock:
                self.status = "finishing"
            if self.agent is None:  # stopped before its agent was built
                raise asyncio.CancelledError
            answered = final is None and not self._cancel.is_set() and self._answered()
            if final is None and not self._cancel.is_set() and not answered:
                raise RuntimeError("Native stream ended without an AgentResult")
            stop = final.stop_reason if final else "end_turn" if answered else "cancelled"
            if self._closed and stop == "cancelled":
                # Shutdown: the journal keeps the run active, so the next process continues it.
                return
            status = {"checkpoint": "checkpointed", "interrupt": "interrupted", "cancelled": "cancelled"}.get(stop, "completed")
            if stop not in ("checkpoint", "interrupt", "cancelled", "end_turn", "stop_sequence"):
                status = "failed"
            await self._drain_callbacks()
            # Strands' native SnapshotSessionManager(save_latest_on="invocation") already persisted
            # snapshot_latest on AfterInvocationEvent; only write an extra immutable snapshot when
            # checkpointing/pausing requires an addressed checkpoint id.
            async with self._lock:
                self.agent.state.set(STEERING_STATE_KEY, self.steering)
                if self.options.get("checkpointing") or status in ("checkpointed", "interrupted"):
                    self.snapshot_id = await self.session_manager.save_snapshot(self.agent, is_latest=False)
                else:
                    self.snapshot_id = None
                self.messages = _wire(self.agent.messages)
                self.checkpoint = _wire(final.checkpoint) if final else None
                self.interrupts = _wire(final.interrupts or []) if final else []
                self.result = _wire(final)
                self.status = status
                if self.checkpoint is not None:
                    await self._emit_locked("checkpoint", checkpoint=self.checkpoint)
                if self.interrupts:
                    await self._emit_locked("interrupt", interrupts=self.interrupts)
                await self._expire_children_locked()
                await self._emit_locked("run_finished", stop_reason=stop, status=status, result=self.result)
        except asyncio.CancelledError:
            if not self._closed:
                await self._fail("The run was stopped before it finished.", cancelled=True)
        except Exception as error:
            await self._fail(error)
        finally:
            # This is admission of accepted user input after stream_async has
            # exited, not a replacement execution/retry loop. During native
            # execution AfterInvocationEvent.resume handles all continuations.
            current_task = asyncio.current_task()
            async with self._lock:
                # Request context is scoped to the run that carried it; a steering
                # follow-up run must not inherit stale browser state.
                self.request_context = None
                await self._settle_steering()
                if self.task is current_task and self._sse_subscribers:
                    for queue in tuple(self._sse_subscribers):
                        queue.put_nowait(None)
            self._changed.set()

    def _reserve(self, prompt: Any, *, request_context: str | None = None, restart: bool = False) -> None:
        """Atomic loop-local admission shared by start, idle steering and a restart's continuation
        (which keeps the interrupted run's id, input, replay cursor and recovery count)."""
        if not restart:
            self.run_id = uuid.uuid4().hex
            self.input = _wire(prompt)
            self.replay_after = self.sequence
            self.recoveries = 0
        self.status = "starting"
        self.error = None
        self.request_context = request_context or None
        self._run_input = prompt
        self._cancel = threading.Event()
        self._results.clear()
        self._inputs.clear()
        self._tool_names.clear()
        self._background_results.clear()
        self._attempt = 0
        self._cycle = None
        self._model_attempt = 0
        self._retried = None
        self._tools_in_flight.clear()
        self.task = asyncio.create_task(self._execute(restart), name=f"panel-{self.session_id}-{self.run_id}")
        self.task.add_done_callback(lambda done: None if done.cancelled() else done.exception())

    async def _track_node(self, kind: str, node_id: str) -> None:
        if kind == "multiagent_node_start":
            self._nodes[node_id] += 1
        elif kind == "multiagent_node_stop" and self._nodes[node_id] > 0:
            self._nodes[node_id] -= 1
            if not self._nodes[node_id]:
                await self._mark_steering([steer.id for steer in self._user_steering.take(node_id)], "expired")

    @property
    def user_steering(self) -> UserSteering:
        """The user's messages to this session's agents, read at each agent's next model call."""
        return self._user_steering

    def running_children(self) -> set[str]:
        """The child agents a message can name now."""
        children: set[str] = {node for node, count in self._nodes.items() if count > 0}
        if self._subagents:
            children.add(SUBAGENT)
        if self._repairs:
            children.add(FIXER_NAME)
        return children

    async def _expire_children_locked(self) -> None:
        """As a run ends, the children that ran in it are gone: their unread messages expire."""
        self._subagents.clear()
        self._nodes.clear()
        for steer in self._user_steering.take():
            # The root reads its messages at its next run; the tool fixer runs on past the run that started it.
            if steer.target == ROOT or (steer.target == FIXER_NAME and self._repairs):
                self._user_steering.send(steer)
            else:
                await self._mark_steering_locked([steer.id], "expired")

    async def _settle_steering(self) -> None:
        """Called under _lock once a run has ended. The root's unread messages start the next run as its input,
        unless the run paused, failed or was cancelled: then they wait for the root's next model call."""
        await self._expire_children_locked()
        if self._closed or self.recovery_required or self._cancel.is_set() or self.status != "completed":
            return
        await self._start_steering_run(self._user_steering.take(ROOT))

    async def _start_steering_run(self, steers: list[Steer]) -> None:
        """Called under _lock: the root's messages, as a new run's input."""
        if not steers:
            return
        self._reserve("\n\n".join(steer.message for steer in steers))
        await self._mark_steering_locked([steer.id for steer in steers], "applied")

    async def _fail(self, error: Any, *, cancelled: bool = False) -> None:
        async with self._lock:
            self.status = "cancelled" if cancelled else "failed"
            # Preserve the history (including completed tools) so a new message or reload cannot
            # roll back and repeat side effects. The session always stays open: the next message
            # continues from this snapshot, or from the snapshot_latest the session manager saved
            # after the last message when this save fails.
            agent, drop = self.agent, cancelled
            if agent is not None:
                self.messages = _wire(agent.messages)
                agent.state.set(STEERING_STATE_KEY, self.steering)
                try:
                    await self.session_manager.save_snapshot(agent, is_latest=True)
                    self.snapshot_id = None
                except Exception:
                    _LOGGER.exception("session_id=<%s> | saving the failed run's history failed", self.session_id)
                    self.snapshot_id, drop = None, True
            if drop and agent is not None:
                # A stopped instance may be wedged mid-call: the next message builds a fresh one.
                self.agent = None
                await self._dispose(agent)
            await self._emit_locked("error", error=_wire(error), recovery_required=False)
            await self._expire_children_locked()
            await self._emit_locked("run_finished", stop_reason="cancelled" if cancelled else "error", status=self.status)

    async def close(self, timeout: float | None = None) -> None:
        if self._closed:
            return
        self._closed = True
        errors: list[Exception] = []
        if self._startup is not None:
            # A build the chat's opening started: its agent is cleaned up below with the rest.
            await asyncio.gather(self._startup, return_exceptions=True)
        try:
            if self.agent is not None:
                if self.status in _ACTIVE:
                    # Save mid-run messages before shutdown so a restarted process continues where this left off.
                    with suppress(Exception):
                        await self.session_manager.save_snapshot(self.agent, is_latest=True)
                try:
                    # A plain cancel ends the answer with "Cancelled by user", which the next process would take for it.
                    await asyncio.to_thread(self.agent.cancel, after_current_tools=True, cancel_background_tasks=True)
                except Exception as error:
                    errors.append(error)
            if self.task is not None and not self.task.done():
                if timeout is not None:
                    try:
                        await asyncio.wait_for(asyncio.shield(self.task), timeout)
                    except TimeoutError:
                        self.task.cancel()
                        await asyncio.gather(self.task, return_exceptions=True)
                else:
                    await asyncio.gather(self.task, return_exceptions=True)
            if self.agent is not None:
                try:
                    await asyncio.to_thread(self.agent.cancel, cancel_background_tasks=True)
                except Exception as error:
                    errors.append(error)
                if self.agent.memory_manager is not None:
                    await self.agent.memory_manager.flush()
        finally:
            try:
                if self.agent is not None:
                    await asyncio.to_thread(self.agent.cleanup)
            finally:
                with self._callback_lock:
                    self._callback_closed = True
                await self._drain_callbacks()
                await self._flush_persist()
                for queue in tuple(self._sse_subscribers):
                    queue.put_nowait(None)
        if errors:
            raise ExceptionGroup("Native background cancellation failed", errors)


class PanelRuntimeManager:
    """Loop-local runtime registry; all entrypoints are asynchronous.

    storage_factory takes a user_id and returns user-scoped native Storage.
    factory may be specified here or per start/get (GET uses persisted config).
    """

    def __init__(
        self, *, factory: AgentFactory | None = None,
        storage_factory: Callable[[str], Storage] = get_user_session_storage,
        history_limit: int = 2048, history_bytes: int = 8 * 1024 * 1024,
        shutdown_timeout: float | None = None,
    ) -> None:
        if history_limit < 1 or history_bytes < 1 or (shutdown_timeout is not None and shutdown_timeout <= 0):
            raise ValueError("History limits and shutdown timeout must be positive")
        self.factory, self.storage_factory = factory, storage_factory
        self.history_limit, self.history_bytes = history_limit, history_bytes
        self.shutdown_timeout = shutdown_timeout
        self._sessions: dict[tuple[str, str], SessionRun] = {}
        self._unsaved: set[tuple[str, str]] = set()
        self._locks: dict[tuple[str, str], asyncio.Lock] = {}
        self._closed = False

    def _key(self, user_id: str, session_id: str) -> tuple[str, str]:
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("user_id must be nonempty")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be nonempty")
        return user_id, session_id

    async def _get_locked(self, key: tuple[str, str], factory: AgentFactory | None, *, create: bool) -> SessionRun | None:
        if self._closed:
            raise RuntimeConflict("Runtime manager is shut down")
        session = self._sessions.get(key)
        if session is None:
            session = SessionRun(*key, self.storage_factory(key[0]), history_limit=self.history_limit,
                                 history_bytes=self.history_bytes, factory=factory or self.factory)
            # Storage is read once for a new chat: looked for first, then started.
            if key not in self._unsaved and not await session._load():
                self._unsaved.add(key)
            if key in self._unsaved and not create:
                return None
            self._unsaved.discard(key)
            self._sessions[key] = session
            if session._interrupted and session.factory is not None:
                await session._resume_interrupted()
        elif factory is not None and session.factory is None:
            session.factory = factory
        return session

    def user_steering(self, user_id: str, session_id: str) -> UserSteering | None:
        """A loaded session's ``UserSteering`` intervention, for an agent of the session's that runs outside its
        runs (the tool fixer), so the user can message it from the panel."""
        session = self._sessions.get(self._key(user_id, session_id))
        return session.user_steering if session is not None else None

    async def get(self, user_id: str, session_id: str, *, factory: AgentFactory | None = None) -> SessionRun | None:
        key = self._key(user_id, session_id)
        async with self._locks.setdefault(key, asyncio.Lock()):
            return await self._get_locked(key, factory, create=False)

    async def start(
        self, user_id: str, session_id: str, message: Any = None, action: str = "message",
        interrupt_responses: list[dict[str, Any]] | None = None, *, factory: AgentFactory | None = None,
        selection: Mapping[str, Any] | None = None, options: Mapping[str, Any] | None = None,
        request_context: str | None = None,
    ) -> SessionRun:
        key = self._key(user_id, session_id)
        if action not in ("message", "resume", "interrupt"):
            raise ValueError("action must be message, resume, or interrupt")
        stopping = self._sessions.get(key)
        if stopping is not None and stopping.task is not None and stopping._cancel.is_set():
            # As in steer(): the cancelled invocation returns first, then the next one starts.
            await asyncio.wait([stopping.task])
        async with self._locks.setdefault(key, asyncio.Lock()):
            session = await self._get_locked(key, factory, create=True)
            assert session is not None
            if session.active:
                raise RuntimeConflict("Session already has a reserved invocation")
            if session.recovery_required:
                raise RuntimeConflict("Session requires recovery; inspect snapshot and start a new session")
            for name, value in (("selection", selection), ("options", options)):
                if value is not None:
                    config = _config(value)
                    if session.run_id is not None and config != getattr(session, name):
                        raise RuntimeConflict(f"Session {name} cannot change; use a new session")
                    setattr(session, name, config)
            if session.factory is None:
                raise ValueError("An async agent factory is required")
            if action == "resume":
                if session.status != "checkpointed" or session.checkpoint is None:
                    raise RuntimeConflict("Session is not checkpointed")
                if message is not None or interrupt_responses:
                    raise ValueError("Queue steering separately; checkpoint resume takes no new input")
                prompt = {"checkpointResume": {"checkpoint": copy.deepcopy(session.checkpoint)}}
            elif action == "interrupt":
                if session.status != "interrupted":
                    raise RuntimeConflict("Session is not interrupted")
                if message is not None or not interrupt_responses:
                    raise ValueError("Interrupt resume requires native interruptResponse content blocks")
                expected = {item["id"] for item in session.interrupts}
                ids = [item.get("interruptResponse", {}).get("interruptId") for item in interrupt_responses]
                if len(set(ids)) != len(ids) or set(ids) != expected:
                    raise ValueError("Supply exactly one response for each pending interrupt")
                prompt = copy.deepcopy(interrupt_responses)
            else:
                if session.status in ("checkpointed", "interrupted"):
                    raise RuntimeConflict("Resume the paused session before sending a new message")
                if message is None or interrupt_responses:
                    raise ValueError("message action requires a message and no interrupt responses")
                prompt = copy.deepcopy(message)
            # Reservation is made BEFORE agent startup and persists independently
            # of the requesting HTTP task. Even cancellation of start's caller
            # cannot cancel the owned task or admit a second invocation.
            session._reserve(prompt, request_context=request_context)
            return session

    async def prepare(
        self, user_id: str, session_id: str, *, selection: Mapping[str, Any], options: Mapping[str, Any],
    ) -> None:
        """Build a chat's agent as the chat opens (``SessionRun.prepare``). Until its first message the chat's model and
        options follow what the app shows; after it they are the session's."""
        key = self._key(user_id, session_id)
        async with self._locks.setdefault(key, asyncio.Lock()):
            session = await self._get_locked(key, None, create=True)
            assert session is not None
            if session.run_id is None:
                session.selection, session.options = _config(selection), _config(options)
            await session.prepare()

    async def spoken(self, user_id: str, session_id: str, *, ended: bool) -> None:
        """A voice conversation in this chat began or ended. Voice saves what is said to the chat's Strands session, which
        a waiting chat agent restored before that, so its next message gets one built again from that session."""
        key = self._key(user_id, session_id)
        async with self._locks.setdefault(key, asyncio.Lock()):
            session = self._sessions.get(key)
            if session is not None and not session.active:
                session._spoken, session.snapshot_id = session._spoken + 1, None
                if ended:
                    await session.prepare()

    async def steer(
        self, user_id: str, session_id: str, message: str, *, steering_id: str | None = None,
        agent: str | None = None,
    ) -> dict[str, Any]:
        """Send ``message`` to one agent of the session: the root (``agent`` omitted) or a running child, named as
        the stream names it (``subagent``, or a graph or swarm node's id).

        The agent reads it at its next model call. A message to the idle root starts a run with it as the input; a
        message to a child needs the session's run to be going, and expires if the child finishes first.
        """
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Steering message must be nonempty")
        target = agent or ROOT
        session = await self.get(user_id, session_id)
        if session is None:
            raise KeyError("Unknown session")
        if target == ROOT and session.task is not None and session._cancel.is_set():
            # As Strands' Agent.cancel documents: the cancelled invocation returns first, then the next one starts.
            await asyncio.wait([session.task])
        async with session._lock:
            if session._closed or session.recovery_required:
                raise RuntimeConflict("Session is closed or requires recovery")
            record_id = steering_id or uuid.uuid4().hex
            for record in session.steering:
                if record["id"] == record_id:
                    if record["message"] != message or record.get("agent", ROOT) != target:
                        raise RuntimeConflict("Steering id already has different content")
                    return copy.deepcopy(record)
            if target != ROOT and target not in session.running_children():
                raise RuntimeConflict(f"{target} is not running")
            record = {"id": record_id, "message": message, "status": "queued", "run_id": session.run_id,
                      "agent": target}
            session.steering.append(record)
            if session.agent is not None:
                session.agent.state.set(STEERING_STATE_KEY, session.steering)
            await session._emit_locked("steering_accepted", id=record_id, message=message, agent=target)
            steer = Steer(record_id, target, message)
            if target == ROOT and not session.active and session.status in ("idle", "completed", "cancelled", "failed"):
                await session._start_steering_run([steer])
            else:
                session._user_steering.send(steer)
            return copy.deepcopy(record)

    async def cancel(self, user_id: str, session_id: str) -> dict[str, Any]:
        session = await self.get(user_id, session_id)
        if session is None:
            raise KeyError("Unknown session")
        session._cancel.set()
        if session.agent is not None:
            await asyncio.to_thread(session.agent.cancel, cancel_background_tasks=True)
        return {"session_id": session_id, "run_id": session.run_id, "cancel_requested": True}

    async def snapshot(self, user_id: str, session_id: str, *, factory: AgentFactory | None = None) -> dict[str, Any]:
        session = await self.get(user_id, session_id, factory=factory)
        if session is None:
            raise KeyError("Unknown session")
        return await session.snapshot()

    async def shutdown(self) -> None:
        self._closed = True
        # Join GET construction and registry loads admitted before the close fence.
        # New callers cannot pass _get_locked once the fence is set.
        for lock in list(self._locks.values()):
            async with lock:
                pass
        results = await asyncio.gather(*(session.close(self.shutdown_timeout) for session in self._sessions.values()),
                                       return_exceptions=True)
        errors = [result for result in results if isinstance(result, Exception)]
        if errors:
            raise ExceptionGroup("Panel runtime shutdown failed", errors)
