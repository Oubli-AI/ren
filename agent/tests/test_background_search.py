"""Grok's ``web_search`` runs in the background on every agent: the agent keeps working, the search's progress reaches
the screen while it runs, and its answer reaches the agent at the agent's next model call once it is done.

Offline: a slow stand-in for the Grok agent, no paid model call.
"""

from __future__ import annotations

import asyncio
import copy
import json
import time

import pytest
from strands import Agent
from strands.models.model import Model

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
                                         "start": {"toolUse": {"toolUseId": "search-1", "name": "web_search"}}}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0,
                                         "delta": {"toolUse": {"input": json.dumps({"query": "best e-bike?"})}}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "tool_use"}}
            return
        text = "Searching; meanwhile here is what I know." if len(self.calls) == 2 else "Done."
        yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": text}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn"}}


@pytest.fixture
def slow_grok(monkeypatch: pytest.MonkeyPatch) -> None:
    SlowGrok.finished_at = None
    monkeypatch.setattr(web_tools, "_search_agent",
                        lambda: Agent(model=SlowGrok(), callback_handler=None, load_tools_from_directory=False))


def test_the_agent_keeps_working_while_grok_searches_and_gets_its_answer(slow_grok: None) -> None:
    async def scenario():
        model = Asker()
        policy = web_tools.search_in_background({"agentic": ["*"], "wait_for_completion": True})
        manager = manager_for(factory_for(model, tools=[web_tools.web_search], background_tasks=policy))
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


def test_every_agents_policy_keeps_its_own_entries_and_adds_web_search() -> None:
    assert web_tools.search_in_background(None) == {"always": ["web_search"]}
    assert web_tools.search_in_background(True) == {"always": ["web_search"]}
    assert web_tools.search_in_background(False) is False, "/background off turns it off"
    assert web_tools.search_in_background({"always": ["journal"], "agentic": ["*"]}) == {
        "always": ["journal", "web_search"], "agentic": ["*"]}
