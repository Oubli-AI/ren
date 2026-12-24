"""The ``research_agent`` (Strands' ``subagent`` on Grok) runs in the background on every agent: the agent keeps working,
the research agent's progress reaches the screen while it runs, and its answer reaches the agent at the agent's next model
call once it is done. Its ``agent_type`` is the search effort, fast to max, on xAI's documented reasoning effort.

Offline: a slow stand-in for the Grok agent, no paid model call.
"""

from __future__ import annotations

import asyncio
import copy
import json
import time

import pytest
from strands.models.model import Model
from strands.multiagent import Preset

from agent.api.core import web_tools
from agent.tests.test_panel_runtime import factory_for, manager_for

SEARCH_SECONDS = 1.5


class SlowGrok(Model):
    """Stands in for the Grok search agent: streams its answer in pieces over ``SEARCH_SECONDS``."""

    finished_at: float | None = None

    def get_config(self):
        return {"model_id": "slow-grok"}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        yield {"messageStart": {"role": "assistant"}}
        for piece in ("The Verve+ ", "is the best ", "e-bike."):
            await asyncio.sleep(SEARCH_SECONDS / 3)
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": piece}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn"}}
        SlowGrok.finished_at = time.monotonic()


class Asker(Model):
    """The agent: searches, says it is on it while the search runs, then answers from what the search found."""

    def __init__(self):
        self.calls: list[tuple[float, list]] = []

    def get_config(self):
        return {"model_id": "asker"}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.calls.append((time.monotonic(), copy.deepcopy(messages)))
        yield {"messageStart": {"role": "assistant"}}
        if len(self.calls) == 1:
            yield {"contentBlockStart": {"contentBlockIndex": 0,
                                         "start": {"toolUse": {"toolUseId": "search-1", "name": "research_agent"}}}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps(
                {"task": "Which e-bike is best?", "agent_type": "max"})}}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "tool_use"}}
            return
        text = "Searching; meanwhile here is what I know." if len(self.calls) == 2 else "Done."
        yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": text}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn"}}


@pytest.fixture
def slow_grok(monkeypatch: pytest.MonkeyPatch):
    SlowGrok.finished_at = None
    used: list[str] = []

    class Effort(SlowGrok):
        def __init__(self, level: str) -> None:
            self.level = level

        async def stream(self, *args, **kwargs):
            used.append(self.level)
            async for event in super().stream(*args, **kwargs):
                yield event

    web_tools.research_agent.cache_clear()
    monkeypatch.setattr(web_tools, "_presets", lambda: {level: Preset(model=Effort(level), description=level)
                                                         for level in web_tools.SEARCH_EFFORTS})
    yield used
    web_tools.research_agent.cache_clear()


def test_the_agent_keeps_working_while_the_research_agent_searches_and_gets_its_answer(slow_grok: list[str]) -> None:
    async def scenario():
        model = Asker()
        policy = web_tools.search_in_background({"agentic": ["*"], "wait_for_completion": True})
        manager = manager_for(factory_for(model, tools=[web_tools.research_agent()], background_tasks=policy))
        session = await manager.start("u", "search", "Which e-bike is best?")
        seen: list[tuple[float, dict]] = []
        async for event in session.events(0, run_id=session.run_id):
            seen.append((time.monotonic(), event))
            if event["type"] == "run_finished":
                break
        await manager.shutdown()
        return model, seen

    model, seen = asyncio.run(scenario())
    assert SlowGrok.finished_at is not None
    assert slow_grok == ["max"], "the effort the agent asked for"
    # The agent went on to its next model call while Grok was still searching.
    assert model.calls[1][0] < SlowGrok.finished_at
    receipt = json.dumps(model.calls[1][1][-1])
    assert "Background task dispatched." in receipt
    # Grok's progress reached the screen while it searched.
    progress = [at for at, event in seen if event["type"] == "background_event" and "tool_stream_event" in event["event"]]
    assert progress and min(progress) < SlowGrok.finished_at
    assert "is the best" in json.dumps([event for _, event in seen if event["type"] == "background_event"])
    # The answer reached the agent at its next model call after the search was done.
    last_at, last_messages = model.calls[-1]
    assert last_at >= SlowGrok.finished_at
    assert "The Verve+ is the best e-bike." in json.dumps(last_messages)
    assert seen[-1][1]["type"] == "run_finished"


def test_every_agents_policy_keeps_its_own_entries_and_adds_the_research_agent() -> None:
    assert web_tools.search_in_background(None) == {"always": ["research_agent"]}
    assert web_tools.search_in_background(True) == {"always": ["research_agent"]}
    assert web_tools.search_in_background(False) is False, "/background off turns it off"
    assert web_tools.search_in_background({"always": ["journal"], "agentic": ["*"]}) == {
        "always": ["journal", "research_agent"], "agentic": ["*"]}


def test_the_search_effort_is_strands_agent_type_on_xais_reasoning_effort(monkeypatch: pytest.MonkeyPatch) -> None:
    from agent.api.core import panel_agent

    built: list[dict] = []
    monkeypatch.setattr(panel_agent, "build_model", lambda provider, model_id, **kwargs: built.append(
        {"provider": provider, "model": model_id, **kwargs}) or f"grok-{kwargs['reasoning_effort']}")
    web_tools._presets.cache_clear()
    web_tools.research_agent.cache_clear()
    try:
        tool = web_tools.research_agent()
        spec = tool.tool_spec
        assert spec["name"] == "research_agent"
        effort = spec["inputSchema"]["json"]["properties"]["agent_type"]
        assert effort["enum"] == ["fast", "low", "medium", "high", "xhigh", "max"]
        assert "Omit to use the default ('high')" in effort["description"]
        assert "instructions" not in spec["inputSchema"]["json"]["properties"]
        assert {row["reasoning_effort"] for row in built} == {"low", "medium", "high", "xhigh"}
        assert all(row["provider"] == "xai" and row["hosted_web_search"] for row in built)
        for level, expected in (("fast", "low"), ("low", "low"), ("medium", "medium"), ("high", "high"),
                                ("xhigh", "xhigh"), ("max", "xhigh")):
            resolved = tool._resolve({"task": "x", "agent_type": level})
            assert resolved.model == f"grok-{expected}" and resolved.instructions == web_tools.SEARCH_PROMPT
            assert resolved.tools == []
    finally:
        web_tools._presets.cache_clear()
        web_tools.research_agent.cache_clear()
