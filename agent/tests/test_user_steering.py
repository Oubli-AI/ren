"""A message the user sends one running agent reaches it, through Strands' Guide intervention."""

import asyncio
import copy

import pytest
from strands import Agent, tool
from strands.models.model import Model
from strands.vended_tools.subagent import make_subagent

from agent.api.core.panel_runtime import RuntimeConflict
from agent.api.core.user_steering import ROOT, SUBAGENT, Steer, UserSteering
from agent.tests.test_panel_runtime import OfflineModel, factory_for, finished, manager_for


class ScriptedModel(Model):
    """The root delegates ``child task`` to ``subagent``; the child calls ``pause`` once, then answers."""

    def __init__(self):
        self.calls: list[tuple[str, list]] = []

    def get_config(self):
        return {"model_id": "scripted"}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        first = "".join(block.get("text", "") for block in messages[0]["content"])
        who = "child" if "child task" in first else "root"
        self.calls.append((who, copy.deepcopy(messages)))
        answered = any("toolResult" in block for message in messages for block in message["content"])
        yield {"messageStart": {"role": "assistant"}}
        if answered:
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": f"{who} done"}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "end_turn"}}
            return
        name, arguments = ("subagent", '{"task": "child task"}') if who == "root" else ("pause", "{}")
        yield {"contentBlockStart": {"contentBlockIndex": 0,
                                     "start": {"toolUse": {"toolUseId": f"{who}-call", "name": name}}}}
        yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": arguments}}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "tool_use"}}


def test_a_running_subagent_reads_its_message_at_its_next_model_call():
    async def scenario():
        paused, resume = asyncio.Event(), asyncio.Event()

        @tool
        async def pause() -> str:
            """Wait until the test has sent the child a message."""
            paused.set()
            await resume.wait()
            return "resumed"

        delivered: list[tuple[str, list[Steer]]] = []
        steering = UserSteering(lambda target, steers: delivered.append((target, steers)))
        model = ScriptedModel()
        # The vended subagent tool's default builder hands the child the parent's intervention handlers.
        root = Agent(model=model, tools=[make_subagent(), pause], interventions=[steering], callback_handler=None)
        steering.root = root
        run = asyncio.create_task(root.invoke_async("root task"))
        await asyncio.wait_for(paused.wait(), 5)
        steering.send(Steer("s1", SUBAGENT, "focus on prices"))
        resume.set()
        result = await asyncio.wait_for(run, 5)
        assert result.stop_reason == "end_turn"
        child_calls = [messages for who, messages in model.calls if who == "child"]
        assert child_calls[-1][-1]["role"] == "user"
        assert child_calls[-1][-1]["content"] == [{"text": "[user] focus on prices"}]
        assert all("focus on prices" not in str(messages) for who, messages in model.calls if who == "root")
        assert [(target, [steer.id for steer in steers]) for target, steers in delivered] == [(SUBAGENT, ["s1"])]
        assert steering.take() == []

    asyncio.run(scenario())


def test_messages_name_the_root_the_subagent_and_nodes():
    steering = UserSteering()
    root = Agent(model=OfflineModel(), callback_handler=None)
    steering.root = root
    assert steering.target_of(root) == ROOT
    # The harness rebuilds its subagent child without a name; the vended builder names it after the tool.
    assert steering.target_of(Agent(model=OfflineModel(), callback_handler=None)) == SUBAGENT
    assert steering.target_of(Agent(model=OfflineModel(), name="subagent", callback_handler=None)) == SUBAGENT
    assert steering.target_of(Agent(model=OfflineModel(), name="researcher", callback_handler=None)) == "researcher"
    steering.send(Steer("a", "researcher", "one"))
    steering.send(Steer("b", ROOT, "two"))
    assert [steer.id for steer in steering.take("researcher")] == ["a"]
    assert [steer.id for steer in steering.take()] == ["b"]


def test_the_panel_takes_a_message_only_for_a_running_child_and_expires_it_when_the_child_stops():
    async def scenario():
        manager = manager_for(factory_for(OfflineModel()))
        session = await manager.start("u", "children", "go")
        await finished(session)
        with pytest.raises(RuntimeConflict):
            await manager.steer("u", "children", "too late", agent="subagent")

        entered, release = asyncio.Event(), asyncio.Event()
        manager = manager_for(factory_for(OfflineModel(entered=entered, release=release)))
        session = await manager.start("u", "expiry", "go")
        await entered.wait()
        with pytest.raises(RuntimeConflict):
            await manager.steer("u", "expiry", "nobody", agent="researcher")
        node = {"type": "multiagent_node_start", "node_id": "researcher"}
        await session._translate({"type": "multiagent_node_stream", "node_id": "team", "event": node})
        record = await manager.steer("u", "expiry", "for a child", agent="researcher", steering_id="child")
        assert record["agent"] == "researcher" and record["status"] == "queued"
        await session._translate({**node, "type": "multiagent_node_stop"})
        assert session.steering[0]["status"] == "expired"
        with pytest.raises(RuntimeConflict):
            await manager.steer("u", "expiry", "again", agent="researcher")
        release.set()
        events = await finished(session)
        expired = [event for event in events if event["type"] == "steering_expired"]
        assert [(event["id"], event["agent"]) for event in expired] == [("child", "researcher")]
        await manager.shutdown()

    asyncio.run(scenario())


def test_the_panel_tracks_a_teams_nested_agents_and_refuses_a_finished_one():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()
        manager = manager_for(factory_for(OfflineModel(entered=entered, release=release)))
        session = await manager.start("u", "team", "go")
        await entered.wait()
        # An agent in a nested formation, as ``form_team`` streams it.
        start = {"tool_stream_event": {"tool_use": {"toolUseId": "team-1", "name": "form_team"}, "data": {
            "type": "multiagent_node_stream", "node_id": "research",
            "event": {"type": "multiagent_node_start", "node_id": "analyst"}}}}
        await session._translate(start)
        assert session.running_children() == {"analyst"}
        record = await manager.steer("u", "team", "check the 2025 numbers", agent="analyst")
        assert record["status"] == "queued"
        stop = copy.deepcopy(start)
        stop["tool_stream_event"]["data"]["event"]["type"] = "multiagent_node_stop"
        await session._translate(stop)
        assert session.running_children() == set() and session.steering[0]["status"] == "expired"
        with pytest.raises(RuntimeConflict):
            await manager.steer("u", "team", "again", agent="analyst")
        release.set()
        await finished(session)
        await manager.shutdown()

    asyncio.run(scenario())
