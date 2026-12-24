"""What a Squad run keeps of the teams its lead forms.

The teams are Strands' own ``graph`` and ``swarm`` tools (``strands.vended_tools``), set up in ``core/squad.py``. Their
events are the SDK's (https://strandsagents.com/docs/user-guide/sdk/streaming/); this module keeps the fields the page draws.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, Callable, Iterator, Mapping
from datetime import datetime, timezone
from typing import Final

from strands import Agent
from strands.middleware import ExecuteToolContext, ExecuteToolStage
from strands.middleware.types import MiddlewareNext
from strands.multiagent.base import MultiAgentResult, NodeResult
from strands.types._events import ToolStreamEvent
from strands.types.events import TypedEvent
from strands.types.session import encode_bytes_values

JsonDict = dict[str, object]

#: The names Strands gives its team tools.
TEAM_TOOLS: Final[frozenset[str]] = frozenset({"graph", "swarm"})


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _tool_use(value: object) -> JsonDict | None:
    """Which tool call a stream belongs to. Its input is in the agent's message, once, not on every event."""
    return {"toolUseId": value.get("toolUseId"), "name": value.get("name")} if isinstance(value, Mapping) else None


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
        # A model's encrypted reasoning is for that model alone: the page can't read it, and it is most of a long run.
        content = [block for block in message["content"] if "redactedContent" not in block.get("reasoningContent", {})]
        return {"message": encode_bytes_values({**message, "content": content})}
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


def _node_result(result: object) -> JsonDict | None:
    """How a step ended. What its agents said is already in the run, as their own messages."""
    if not isinstance(result, NodeResult):
        return None
    failed = next(_errors(result), None)
    return {"status": result.status.value, "execution_time": result.execution_time,
            "accumulated_usage": dict(result.accumulated_usage),
            "result": {"type": "exception", "message": failed} if failed is not None else None}


def _errors(result: NodeResult) -> Iterator[str]:
    if isinstance(result.result, Exception):
        yield str(result.result) or type(result.result).__name__
    elif isinstance(result.result, MultiAgentResult):
        for inner in result.result.results.values():
            yield from _errors(inner)


def filter_event(event: Mapping[str, object]) -> JsonDict | None:
    """Keep what the page draws from one ``stream_async`` event, as the docs' ``filter_event`` does (Event
    Serialization, https://strandsagents.com/docs/user-guide/concepts/streaming/)."""
    kind = event.get("type")
    node_id = event.get("node_id")
    if kind == "multiagent_node_stream":
        inner = event.get("event")
        nested = filter_event(inner) if isinstance(inner, Mapping) else None
        return None if nested is None else {"type": kind, "node_id": node_id, "event": nested}
    if kind == "multiagent_node_start":
        return {"type": kind, "node_id": node_id, "node_type": event.get("node_type"), "at": now()}
    if kind == "multiagent_node_stop":
        return {"type": kind, "node_id": node_id, "node_result": _node_result(event.get("node_result")), "at": now()}
    if kind == "multiagent_node_interrupt":
        return {"type": kind, "node_id": node_id, "at": now()}
    if kind == "multiagent_handoff":
        return {"type": kind, "from_node_ids": event.get("from_node_ids"), "to_node_ids": event.get("to_node_ids"),
                "message": event.get("message"), "at": now()}
    if kind == "multiagent_node_cancel":
        return {"type": kind, "node_id": node_id, "message": event.get("message"), "at": now()}
    if kind == "multiagent_result":
        return None
    return _filter_agent_event(event)


def is_step_event(event: Mapping[str, object]) -> bool:
    """True for a team's own events, however deep: agents starting and ending, and handoffs."""
    stream = event.get("tool_stream_event")
    inner = stream.get("data") if isinstance(stream, Mapping) else event.get("event")
    return is_step_event(inner) if isinstance(inner, Mapping) else "type" in event


def keep_teams(agent: Agent, record: Callable[[JsonDict], None]) -> None:
    """``record`` what the agent's ``graph`` and ``swarm`` calls stream, for the page that draws them.

    Strands' tool middleware (https://strandsagents.com/docs/user-guide/sdk/agents/middleware/). A call's input, which
    is the team's design, is kept once, with its first event. The agent's own stream goes on with only the steps; what
    each agent of the team says and does is in the record.
    """

    async def keep(
        context: ExecuteToolContext, call: MiddlewareNext[ExecuteToolContext, TypedEvent],
    ) -> AsyncGenerator[TypedEvent, None]:
        tool_use: JsonDict = {**context.tool_use}
        async for event in call(context):
            if context.tool_use["name"] not in TEAM_TOOLS or not isinstance(event, ToolStreamEvent):
                yield event
                continue
            data = event["tool_stream_event"]["data"]
            kept = filter_event(data) if isinstance(data, Mapping) else None
            if kept is None:
                continue
            record({"tool_stream_event": {"tool_use": tool_use, "data": kept}})
            tool_use = {"toolUseId": tool_use["toolUseId"], "name": tool_use["name"]}
            if is_step_event(kept):
                yield ToolStreamEvent(context.tool_use, kept)

    agent.add_middleware(ExecuteToolStage, keep)
