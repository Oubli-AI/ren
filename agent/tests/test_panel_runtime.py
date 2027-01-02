"""Offline native Strands 1.56 integration; no provider credentials or network."""

import asyncio
import copy
import gc
import json
import threading
import time
import weakref
from unittest.mock import AsyncMock, Mock

import grpc
import grpc.aio
import httpx
import pytest
from strands import Agent, tool
from pydantic import BaseModel
from strands.agent.agent_result import AgentResult
from strands.hooks.events import AfterToolCallEvent, BeforeToolCallEvent
from strands.event_loop._retry import ModelRetryStrategy
from strands.agent.conversation_manager import NullConversationManager
from strands.types.exceptions import ContextWindowOverflowException, ModelThrottledException
from strands.interrupt import Interrupt
from strands.models.model import Model
from strands.multiagent.base import MultiAgentResult, NodeResult
from strands.session import SnapshotSessionManager
from strands.storage import InMemoryStorage
from strands.telemetry.metrics import EventLoopMetrics
from strands.vended_plugins.goal import GoalLoop

from agent.api.core import panel_runtime
from agent.api.core.failure_note import FAILURE_NOTE_INJECTOR, describe
from agent.api.core.panel_agent import TimeoutRetryStrategy
from agent.api.core.panel_runtime import (
    REQUEST_CONTEXT_INJECTOR, STEERING_STATE_KEY, PanelRuntimeManager, ReplayOverflow, RuntimeConflict, _wire, is_model_timeout,
)

from agent.api.core.panel_storage import thread_agent_id


class OfflineModel(Model):
    def __init__(self, *, tools=(), entered=None, release=None, on_call=None):
        self.tools = tools
        self.entered, self.release, self.on_call = entered, release, on_call
        self.calls = []

    def get_config(self):
        return {"model_id": "offline"}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.calls.append(copy.deepcopy(messages))
        if self.entered:
            self.entered.set()
        if self.release:
            await self.release.wait()
        if self.on_call:
            await self.on_call(len(self.calls))
        uses = self.tools if not any("toolResult" in b for m in messages for b in m["content"]) else ()
        yield {"messageStart": {"role": "assistant"}}
        if uses:
            for index, name in enumerate(uses):
                yield {"contentBlockStart": {"contentBlockIndex": index,
                    "start": {"toolUse": {"toolUseId": f"call-{index}", "name": name}}}}
                yield {"contentBlockDelta": {"contentBlockIndex": index, "delta": {"toolUse": {"input": "{}"}}}}
                yield {"contentBlockStop": {"contentBlockIndex": index}}
        else:
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"reasoningContent": {"text": "thinking"}}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"contentBlockDelta": {"contentBlockIndex": 1, "delta": {"text": "answer"}}}
            yield {"contentBlockStop": {"contentBlockIndex": 1}}
        yield {"messageStop": {"stopReason": "tool_use" if uses else "end_turn"}}
        yield {"metadata": {"usage": {"inputTokens": 3, "outputTokens": 2, "totalTokens": 5},
                            "metrics": {"latencyMs": 1}}}


def factory_for(model, *, tools=(), hooks=(), plugins=(), checkpointing=False, background_tasks=None, constructed=None, **agent_options):
    async def factory(*, user_id, session_id, selection, options, runtime_options):
        runtime_options = {**runtime_options, "hooks": [*runtime_options["hooks"], *hooks],
                           "plugins": [*runtime_options["plugins"], *plugins]}
        agent = await asyncio.to_thread(Agent, model=model, tools=list(tools), checkpointing=checkpointing,
                                       background_tasks=background_tasks, **runtime_options, **agent_options)
        if constructed is not None:
            constructed.append(agent)
        return agent
    return factory


def manager_for(factory, **kwargs):
    users = {}
    storage_factory = lambda user: users.setdefault(user, InMemoryStorage())
    return PanelRuntimeManager(factory=factory, storage_factory=storage_factory, **kwargs)


async def finished(session, after=0):
    await session.wait()
    events = [event async for event in session.events(after, run_id=session.run_id)]
    assert events[-1]["type"] == "run_finished", events
    return events


def test_reservation_disconnect_reconnect_and_long_lived_agent():
    async def scenario():
        startup, construct = asyncio.Event(), asyncio.Event()
        entered, release = asyncio.Event(), asyncio.Event()
        agents = []
        build = factory_for(OfflineModel(entered=entered, release=release), constructed=agents)

        async def factory(**kwargs):
            startup.set()
            await construct.wait()
            return await build(**kwargs)

        manager = manager_for(factory)
        session = await manager.start("u", "s", "hello", selection={"model_id": "offline", "provider": "test"})
        await startup.wait()
        with pytest.raises(RuntimeConflict, match="reserved"):
            await manager.start("u", "s", "second")
        construct.set()
        await entered.wait()
        snapshot = await manager.snapshot("u", "s")
        assert snapshot["messages"] == []
        assert snapshot["input"] == "hello"
        assert snapshot["replay_after"] == 0
        stream = session.sse(snapshot["replay_after"], run_id=session.run_id)
        assert "run_started" in await anext(stream)
        await stream.aclose()  # HTTP disconnect does not own the native task.
        waiter = asyncio.create_task(session.wait())
        await asyncio.sleep(0)
        waiter.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiter
        assert not session.task.done()
        release.set()
        events = await finished(session)
        assert [e["data"] for e in events if e["type"] == "text_delta"] == ["answer"]
        assert [e["data"] for e in events if e["type"] == "reasoning_delta"] == ["thinking"]
        assert not any(e["type"] == "background_event" for e in events)
        assert events[-1]["result"]["metrics"]["accumulated_usage"]["totalTokens"] == 5
        assert "traces" not in events[-1]["result"]["metrics"]
        cursor = session.sequence
        same = await manager.start("u", "s", "next")
        assert same is session
        second = await finished(same, cursor)
        assert second[0]["sequence"] == cursor + 1
        assert len(agents) == 1
        snap = await same.snapshot()
        assert snap["replay_after"] == same.sequence
        assert len(snap["messages"]) == 4
        with pytest.raises(RuntimeConflict, match="selection"):
            await manager.start("u", "s", "no", selection={"model_id": "other"})
        await manager.shutdown()

    asyncio.run(scenario())


def test_user_isolation_and_parallel_sessions():
    async def scenario():
        manager = manager_for(factory_for(OfflineModel()))
        a, b = await asyncio.gather(manager.start("a", "same", "A"), manager.start("b", "same", "B"))
        await asyncio.gather(a.wait(), b.wait())
        assert a.agent is not b.agent
        assert (await a.snapshot())["messages"][0]["content"] == [{"text": "A"}]
        assert (await b.snapshot())["messages"][0]["content"] == [{"text": "B"}]
        assert await manager.get("unknown", "same") is None
        with pytest.raises(KeyError):
            await manager.cancel("unknown", "same")
        await manager.shutdown()

    asyncio.run(scenario())


def test_native_checkpoint_restart_resume_and_queued_steering():
    async def scenario():
        calls = []

        @tool
        async def work() -> str:
            """Record the tool invocation."""
            calls.append("work")
            return "done"

        model = OfflineModel(tools=("work",))
        factory = factory_for(model, tools=[work], checkpointing=True)
        first = manager_for(factory)
        session = await first.start("u", "checkpoint", "work", selection={"model_id": "offline"}, options={"checkpointing": True})
        events = await finished(session)
        assert session.status == "checkpointed", events
        assert session.checkpoint["position"] == "after_model"
        assert calls == []
        await first.steer("u", "checkpoint", "prefer brief output", steering_id="direction")
        await first.shutdown()

        # A fresh registry restores with a factory selected using persisted config.
        received = []
        async def restore_factory(**kwargs):
            received.append((kwargs["selection"], kwargs["options"]))
            return await factory(**kwargs)

        second = PanelRuntimeManager(storage_factory=first.storage_factory)
        restored = await second.get("u", "checkpoint", factory=restore_factory)
        assert restored is not None
        # GET reads the saved session: it builds no agent and invokes nothing.
        assert received == [] and restored.agent is None and len(model.calls) == 1
        assert restored.steering[0]["status"] == "queued"
        cursor = restored.sequence
        await second.start("u", "checkpoint", action="resume")
        await finished(restored, cursor)
        assert received == [({"model_id": "offline"}, {"checkpointing": True})]
        assert restored.checkpoint["position"] == "after_tools"
        assert calls == ["work"]
        assert restored.steering[0]["status"] == "queued"
        cursor = restored.sequence
        await second.start("u", "checkpoint", action="resume")
        events = await finished(restored, cursor)
        assert restored.status == "completed", events
        assert calls == ["work"]
        assert "prefer brief output" in json.dumps(model.calls[-1])
        # Guide injects the message as a user message, which the conversation keeps.
        assert {"text": "[user] prefer brief output"} in [
            block for message in restored.agent.messages if message["role"] == "user" for block in message["content"]]
        assert [e["id"] for e in events if e["type"] == "steering_applied"] == ["direction"]
        await second.shutdown()

    asyncio.run(scenario())


def test_native_interrupt_restart_resume_without_rerunning_model_or_tools():
    async def scenario():
        calls = []

        @tool
        async def approve() -> str:
            """Do approved work."""
            calls.append("approved")
            return "done"

        def approval(event: BeforeToolCallEvent):
            if event.tool_use["name"] == "approve":
                assert event.interrupt("approval", reason={"question": "Proceed?"}) == "yes"

        model = OfflineModel(tools=("approve",))
        factory = factory_for(model, tools=[approve], hooks=[approval])
        manager = manager_for(factory)
        session = await manager.start("u", "interrupt", "go")
        events = await finished(session)
        assert session.status == "interrupted", events
        assert calls == []
        await manager.steer("u", "interrupt", "be concise")
        with pytest.raises(RuntimeConflict, match="paused"):
            await manager.start("u", "interrupt", "new")
        with pytest.raises(ValueError, match="exactly one"):
            await manager.start("u", "interrupt", action="interrupt", interrupt_responses=[{"interruptResponse": {"interruptId": "wrong", "response": "yes"}}])
        await manager.shutdown()
        restored_manager = PanelRuntimeManager(factory=factory, storage_factory=manager.storage_factory)
        restored = await restored_manager.get("u", "interrupt")
        assert restored.status == "interrupted"
        cursor = restored.sequence
        await restored_manager.start("u", "interrupt", action="interrupt", interrupt_responses=[
            {"interruptResponse": {"interruptId": restored.interrupts[0]["id"], "response": "yes"}},
        ])
        events = await finished(restored, cursor)
        assert restored.status == "completed", events
        assert calls == ["approved"]
        assert len(model.calls) == 2
        assert "be concise" in json.dumps(model.calls[-1])
        await restored_manager.shutdown()

    asyncio.run(scenario())


def test_steering_waits_for_entire_tool_batch_and_results_are_deduplicated():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()
        count = 0

        @tool
        async def left() -> str:
            """First concurrent tool."""
            nonlocal count
            count += 1
            if count == 2:
                entered.set()
            await release.wait()
            return "left result"

        @tool
        async def right() -> str:
            """Second concurrent tool."""
            nonlocal count
            count += 1
            if count == 2:
                entered.set()
            await release.wait()
            return "right result"

        model = OfflineModel(tools=("left", "right"))
        manager = manager_for(factory_for(model, tools=[left, right]))
        session = await manager.start("u", "batch", "go")
        await entered.wait()
        accepted = await manager.steer("u", "batch", "change direction", steering_id="s1")
        assert accepted["status"] == "queued"
        assert await manager.steer("u", "batch", "change direction", steering_id="s1") == accepted
        assert len(model.calls) == 1
        assert session.agent.state.get(STEERING_STATE_KEY)[0]["status"] == "queued"
        release.set()
        events = await finished(session)
        results = [e for e in events if e["type"] == "tool_result"]
        assert {e["id"] for e in results} == {"call-0", "call-1"}
        assert len(results) == 2
        applied = next(e for e in events if e["type"] == "steering_applied")
        assert applied["sequence"] > max(e["sequence"] for e in results)
        assert model.calls[1][-1]["content"][0] == {"text": "[user] change direction"}
        assert model.calls[1][-2]["role"] == "user" and all("toolResult" in block for block in model.calls[1][-2]["content"])
        assert "change direction" in json.dumps(session.agent.messages)
        await manager.shutdown()

    asyncio.run(scenario())


def test_late_steering_preserves_goal_loop_resume_content():
    async def scenario():
        validating, release = asyncio.Event(), asyncio.Event()
        attempts = 0

        async def validate(response, agent):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                validating.set()
                await release.wait()
                return {"passed": False, "feedback": "goal feedback"}
            return True

        goal = GoalLoop(goal=validate, max_attempts=2, resume_prompt_template=lambda feedback: [{"text": feedback}])
        model = OfflineModel()
        manager = manager_for(factory_for(model, plugins=[goal]))
        session = await manager.start("u", "goal", "go")
        await validating.wait()
        await manager.steer("u", "goal", "late direction")
        release.set()
        events = await finished(session)
        assert session.status == "completed", events
        assert len(model.calls) == 2
        assert "goal feedback" in json.dumps(model.calls[1])
        assert "late direction" in json.dumps(model.calls[1])
        assert len([e for e in events if e["type"] == "steering_applied"]) == 1
        await manager.shutdown()

    asyncio.run(scenario())


def test_nested_translation_ids_results_and_background_callback_threads():
    async def scenario():
        manager = manager_for(factory_for(OfflineModel()))
        session = await manager.start("u", "nested", "go")
        await session.wait()
        before = session.sequence
        use = {"toolUseId": "parent", "name": "formation", "input": {}}
        nested = {"tool_stream_event": {"tool_use": use, "data": {
            "type": "multiagent_node_stream", "node_id": "graph", "event": {
                "type": "multiagent_node_stream", "node_id": "child", "event": {"data": "child text", "delta": {}}}}}}
        await session._translate(nested)
        await session._translate({"tool_stream_event": {"tool_use": use, "data": {"type": "progress", "percent": 50}}})
        await session._translate({"event": {"contentBlockDelta": {"delta": {"text": "duplicate raw"}}}})
        result = {"toolUseId": "same-id", "status": "success", "content": [{"text": "ok"}]}
        await session._translate({"tool_result": result}, ("a",))
        await session._translate({"message": {"content": [{"toolResult": result}]}}, ("a",))
        await session._translate({"tool_result": result}, ("b",))
        session.agent.state.set("strands.background_tasks", [{"tool_use_id": "parent", "task_id": "background-1"}])
        await asyncio.to_thread(session._callback, tool_stream_event={"tool_use": use, "data": "background progress"})
        await asyncio.sleep(0)
        if session._callback_tasks:
            await asyncio.gather(*session._callback_tasks)
        # Strands copies the agent's invocation state onto each delta; the page gets only what the delta says.
        state = {"messages": [{"role": "user", "content": [{"text": "x" * 10_000}]}], "system_prompt": "private",
                 "tool_config": {"tools": []}, "agent": session.agent}
        delta = {"data": "live", "delta": {"text": "live"}}
        call = {"type": "tool_use_stream", "delta": {}, "current_tool_use": {"toolUseId": "t", "name": "read", "input": "{"}}
        progress = {"type": "progress", "percent": 50}
        for data in (
            {**delta, **state}, {**call, **state}, {"init_event_loop": True, **state}, progress,
            {"tool_stream_event": {"tool_use": use, "data": {
                "type": "multiagent_node_stream", "node_id": "child", "event": {**delta, **state}}}},
        ):
            session._callback(tool_stream_event={"tool_use": use, "data": data})
        await asyncio.sleep(0)
        await asyncio.gather(*session._callback_tasks)
        streamed = [e["event"]["tool_stream_event"]["data"] for e in list(session._history)[-4:]]
        assert streamed == [delta, call, progress, {"tool_stream_event": {"tool_use": use, "data": {
            "type": "multiagent_node_stream", "node_id": "child", "event": delta}}}]
        events = [e async for e in session.events(before)]
        assert events[0]["node_path"] == ["parent", "graph", "child"]
        assert events[0]["data"] == "child text"
        assert events[1]["type"] == "tool_progress"
        assert events[1]["data"] == {"type": "progress", "percent": 50}
        assert len([e for e in events if e["type"] == "tool_result"]) == 2
        assert len([e for e in events if e["type"] == "text_delta"]) == 1
        assert events[-1]["type"] == "background_event"
        session.agent.state.delete("strands.background_tasks")
        await manager.shutdown()

    asyncio.run(scenario())


class OverflowOnce(OfflineModel):
    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        if not self.calls:
            self.calls.append(copy.deepcopy(messages))
            raise ContextWindowOverflowException("full")
        async for event in super().stream(messages, tool_specs=tool_specs, system_prompt=system_prompt, **kwargs):
            yield event


def _injected_text(model, call=-1):
    return "".join(block.get("text", "") for block in model.calls[call][-1]["content"])


def test_context_overflow_respawns_seamlessly_on_the_same_session():
    async def scenario():
        agents = []
        model = OverflowOnce()
        factory = factory_for(model, constructed=agents, conversation_manager=NullConversationManager())
        manager = manager_for(factory)
        reference = "page text " * 100_000  # ~1 MB of browser context, far past a quarter of the window
        session = await manager.start("u", "overflow-session", "remember this", request_context=reference)
        run_id = session.run_id
        events = await finished(session)
        assert session.status == "completed" and session.run_id == run_id
        assert events[-1]["status"] == "completed"
        assert not [event for event in events if event["type"] == "error"]
        assert [event.get("silent") for event in events if event["type"] == "retry"] == [True]
        assert len(agents) == 2
        assert agents[0] is not agents[1]
        assert agents[1]._session_manager is session.session_manager
        assert agents[0]._session_manager is session.session_manager
        user_texts = [
            block["text"] for message in agents[1].messages if message["role"] == "user"
            for block in message["content"] if "text" in block
        ]
        assert user_texts.count("remember this") == 1
        assert any(
            block.get("text") == "answer"
            for message in agents[1].messages if message["role"] == "assistant"
            for block in message["content"]
        )
        # The fresh instance's call carries the context cut to fit the window, and why the last one stopped.
        injected = _injected_text(model)
        assert "[recovery]" not in injected
        assert "[reference context shortened to fit]" in injected
        assert len(injected) < len(reference) // 2
        # Neither is conversation text: the SDK keeps them only as this injector's ``injected`` block,
        # one per message, and the failed attempt's full-size block is gone.
        texts = [block.get("text", "") for message in agents[1].messages for block in message["content"]]
        assert not [text for text in texts if "[recovery]" in text or "page text" in text]
        blocks = [block["injected"] for message in agents[1].messages for block in message["content"]
                  if "injected" in block]
        assert [block["source"] for block in blocks] == [REQUEST_CONTEXT_INJECTOR, FAILURE_NOTE_INJECTOR]
        assert len(blocks[0]["text"]) < len(reference) // 2
        assert "ContextWindowOverflowException" in blocks[1]["text"]
        await manager.shutdown()

    asyncio.run(scenario())


def test_overflow_is_explicit_in_iterator_and_active_snapshot():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()
        manager = manager_for(factory_for(OfflineModel(entered=entered, release=release)), history_limit=2)
        session = await manager.start("u", "overflow", "go")
        await entered.wait()
        await manager.steer("u", "overflow", "one")
        await manager.steer("u", "overflow", "two")
        with pytest.raises(ReplayOverflow):
            await anext(session.events(0))
        snapshot = await session.snapshot()
        assert snapshot["history_incomplete"] is True
        assert snapshot["replay_status"] == "gap"
        assert snapshot["replay_after"] == session.sequence
        assert snapshot["input"] is None
        release.set()
        await session.wait()
        assert (await session.snapshot())["replay_after"] == session.sequence
        assert len(session._history) == 2
        await manager.shutdown()

    asyncio.run(scenario())


def test_cancel_during_startup_and_flush_before_provider_cleanup():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()
        order = []
        model = OfflineModel()
        async def factory(**kwargs):
            entered.set()
            await release.wait()
            agent = await factory_for(model)(**kwargs)
            agent.memory_manager = Mock(flush=AsyncMock(side_effect=lambda: order.append("flush")))
            agent.cleanup = Mock(side_effect=lambda: order.append("cleanup"))
            return agent

        manager = manager_for(factory)
        session = await manager.start("u", "cancel", "go")
        await entered.wait()
        await manager.cancel("u", "cancel")
        release.set()
        events = await finished(session)
        assert events[-1]["status"] == "cancelled"
        assert model.calls == []
        await manager.shutdown()
        assert order[:2] == ["flush", "cleanup"]
        with pytest.raises(RuntimeConflict, match="shut down"):
            await manager.start("u", "another", "go")

    asyncio.run(scenario())


def test_native_cancel_during_model_and_restart_sequence():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()
        model = OfflineModel(entered=entered, release=release)
        factory = factory_for(model)
        manager = manager_for(factory)
        session = await manager.start("u", "cancel-model", "go")
        await entered.wait()
        await manager.cancel("u", "cancel-model")
        release.set()
        events = await finished(session)
        assert events[-1]["stop_reason"] == "cancelled"
        cursor = session.sequence
        await manager.shutdown()
        second = PanelRuntimeManager(factory=factory, storage_factory=manager.storage_factory)
        restored = await second.get("u", "cancel-model")
        assert restored.sequence == cursor
        await second.start("u", "cancel-model", "next")
        events = await finished(restored, cursor)
        assert events[0]["sequence"] == cursor + 1
        assert restored.status == "completed"
        await second.shutdown()

    asyncio.run(scenario())


@pytest.mark.parametrize("fails", [False, True])
def test_a_message_sent_while_the_run_is_stopping_starts_the_next_run(fails):
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()

        class Stopping(OfflineModel):
            async def stream(self, *args, **kwargs):
                async for event in super().stream(*args, **kwargs):
                    if fails and len(self.calls) == 1:
                        raise RuntimeError("refused")
                    yield event

        model = Stopping(entered=entered, release=release)
        manager = manager_for(factory_for(model))
        session = await manager.start("u", "stopped", "go")
        await entered.wait()
        await manager.cancel("u", "stopped")
        sending = asyncio.create_task(manager.steer("u", "stopped", "after the stop", steering_id="late"))
        await asyncio.sleep(0.05)
        release.set()
        await sending
        await session.wait()
        assert session.status == "completed" and len(model.calls) == 2 and session.steering[0]["status"] == "applied"
        assert model.calls[-1][-1]["content"][-1]["text"] == "after the stop"
        await manager.shutdown()

    asyncio.run(scenario())


def test_native_tool_retry_discards_first_result_and_emits_final_once():
    async def scenario():
        attempts = []

        @tool
        async def flaky() -> str:
            """A tool with an application retry policy."""
            attempts.append(len(attempts) + 1)
            return f"attempt {len(attempts)}"

        def retry(event: AfterToolCallEvent):
            if len(attempts) == 1:
                event.retry = True
            else:
                event.result = {**event.result, "content": [{"text": "transformed final"}]}

        manager = manager_for(factory_for(OfflineModel(tools=("flaky",)), tools=[flaky], hooks=[retry]))
        session = await manager.start("u", "retry", "go")
        events = await finished(session)
        assert attempts == [1, 2]
        results = [e for e in events if e["type"] == "tool_result"]
        assert len(results) == 1
        assert results[0]["content"] == [{"text": "transformed final"}]
        assert len([e for e in events if e["type"] == "retry"]) == 1
        await manager.shutdown()

    asyncio.run(scenario())


def test_late_steering_without_goal_uses_native_resume():
    async def scenario():
        model = OfflineModel()
        manager = manager_for(factory_for(model))

        async def on_call(count):
            if count == 1:
                await manager.steer("u", "late", "late instruction")

        model.on_call = on_call
        session = await manager.start("u", "late", "go")
        events = await finished(session)
        assert session.status == "completed", events
        assert len(model.calls) == 2
        assert "late instruction" not in json.dumps(model.calls[0])
        assert "late instruction" in json.dumps(model.calls[1])
        assert len([e for e in events if e["type"] == "steering_applied"]) == 1
        await manager.shutdown()

    asyncio.run(scenario())


def test_native_background_stream_is_thread_safe_and_waited():
    async def scenario():
        threads = []

        @tool
        async def background_work():
            """Stream progress from the native background task runtime."""
            threads.append(threading.get_ident())
            yield {"progress": "working"}
            await asyncio.sleep(0.02)
            yield {"status": "success", "content": [{"text": "background finished"}]}

        manager = manager_for(factory_for(OfflineModel(tools=("background_work",)), tools=[background_work],
                              background_tasks={"always": ["background_work"], "wait_for_completion": True}))
        session = await manager.start("u", "background", "go")
        await asyncio.wait_for(session.wait(), 5)
        events = [e async for e in session.events()]
        assert session.status == "completed", events
        assert threads  # Native async background work is dispatched to the origin loop.
        background = [e for e in events if e["type"] == "background_event"]
        assert background
        assert "background finished" in json.dumps(background)
        assert "background finished" in json.dumps(session.agent.messages)
        assert not session.agent.state.get("strands.background_tasks")
        await manager.shutdown()

    asyncio.run(scenario())


def test_forced_shutdown_has_terminal_status_and_cleans_provider():
    async def scenario():
        entered, blocked = asyncio.Event(), asyncio.Event()
        agents = []
        manager = manager_for(factory_for(OfflineModel(entered=entered, release=blocked), constructed=agents),
                              shutdown_timeout=0.01)
        session = await manager.start("u", "shutdown", "go")
        await asyncio.wait_for(entered.wait(), 3)
        cleanup = agents[0].cleanup = Mock()
        await manager.shutdown()
        assert session.task.done()
        # The journal keeps the run active so the next process continues it.
        assert session.status == "running" and not session.recovery_required
        assert json.loads(await session.storage.read(session.key))["status"] == "running"
        cleanup.assert_called_once()
        await manager.shutdown()
        cleanup.assert_called_once()

    asyncio.run(scenario())


def test_restart_continues_the_interrupted_run_from_the_latest_snapshot():
    async def scenario():
        entered = asyncio.Event()

        @tool
        async def probe() -> str:
            """A tool that is running when the process stops."""
            entered.set()
            await asyncio.Event().wait()
            return "unreachable"

        users = {}
        storage_factory = lambda user: users.setdefault(user, InMemoryStorage())
        first_model = OfflineModel(tools=("probe",))
        manager = PanelRuntimeManager(factory=factory_for(first_model, tools=[probe]), storage_factory=storage_factory,
                                      shutdown_timeout=0.05)
        session = await manager.start("u", "crash", "first", selection={"model_id": "offline"})
        await asyncio.wait_for(entered.wait(), 3)
        run_id = session.run_id
        await manager.shutdown()

        agents = []
        second_model = OfflineModel()
        second = PanelRuntimeManager(factory=factory_for(second_model, tools=[probe], constructed=agents),
                                     storage_factory=storage_factory)
        restored = await second.get("u", "crash")
        assert restored.active and restored.run_id == run_id and not restored.recovery_required
        events = await finished(restored)
        assert events[-1]["status"] == "completed" and not any(e["type"] == "error" for e in events)
        assert [e for e in events if e["type"] == "retry"][0]["silent"] is True
        # The fresh agent restored the saved conversation: the user message is not sent twice and the
        # tool call the first process never answered is closed by the SDK, not run again.
        sent = second_model.calls[0]
        assert [b["text"] for m in sent for b in m["content"] if "text" in b and m["role"] == "user"][0] == "first"
        assert [b.get("text") for m in sent for b in m["content"]].count("first") == 1
        results = [b["toolResult"] for m in sent for b in m["content"] if "toolResult" in b]
        assert results[0]["content"] == [{"text": "Tool was interrupted."}]
        assert "[recovery]" not in json.dumps(sent)
        assert len(agents) == 1 and restored.messages[-1]["role"] == "assistant"
        again = await second.start("u", "crash", "next")
        assert (await finished(again, again.replay_after))[-1]["status"] == "completed"
        await second.shutdown()

    asyncio.run(scenario())


@pytest.mark.parametrize("killed", [False, True])
def test_an_answer_under_way_at_a_restart_is_finished_or_asked_for_again(killed):
    async def scenario():
        entered, release, storage = asyncio.Event(), asyncio.Event(), InMemoryStorage()
        first = PanelRuntimeManager(factory=factory_for(OfflineModel(entered=entered, release=release)),
                                    storage_factory=lambda _: storage)
        session = await first.start("u", "chat", "go", selection={"model_id": "a"}, options={})
        await entered.wait()
        stopping = asyncio.create_task(first.shutdown())
        await asyncio.sleep(0.1)
        if not killed:  # Otherwise the process is killed before the model has answered.
            release.set()
            await stopping

        model = OfflineModel()
        second = PanelRuntimeManager(factory=factory_for(model), storage_factory=lambda _: storage)
        restored = await second.get("u", "chat")
        if killed:
            assert (await finished(restored))[-1]["status"] == "completed"
        assert restored.status == "completed" and len(model.calls) == (1 if killed else 0)
        again = await second.start("u", "chat", "next", selection={"model_id": "a"}, options={})
        await finished(again, again.replay_after)
        assert [message["role"] for message in again.messages] == ["user", "assistant"] * 2
        assert "Cancelled by user" not in json.dumps(again.messages)
        await second.shutdown()
        release.set()
        await stopping

    asyncio.run(scenario())


def test_a_tool_under_way_at_a_restart_finishes_and_the_answer_is_asked_for():
    async def scenario():
        entered, release, storage, runs = asyncio.Event(), asyncio.Event(), InMemoryStorage(), []

        @tool
        async def probe() -> str:
            """A tool that is running when the process stops."""
            runs.append(1)
            entered.set()
            await release.wait()
            return "found"

        first = PanelRuntimeManager(factory=factory_for(OfflineModel(tools=("probe",)), tools=[probe]),
                                    storage_factory=lambda _: storage)
        await first.start("u", "chat", "go", selection={"model_id": "a"}, options={})
        await entered.wait()
        stopping = asyncio.create_task(first.shutdown())
        await asyncio.sleep(0.1)
        release.set()
        await stopping

        model = OfflineModel()
        second = PanelRuntimeManager(factory=factory_for(model, tools=[probe]), storage_factory=lambda _: storage)
        restored = await second.get("u", "chat")
        assert (await finished(restored))[-1]["status"] == "completed"
        assert len(model.calls) == 1 and len(runs) == 1 and "found" in json.dumps(model.calls[0])
        await second.shutdown()

    asyncio.run(scenario())


def test_a_session_locked_by_an_older_runtime_opens_again():
    async def scenario():
        manager = manager_for(factory_for(OfflineModel()))
        session = await manager.start("u", "locked", "first")
        await session.wait()
        session.recovery_required, session.status = True, "cancelled"
        async with session._lock:
            await session._persist()
        second = PanelRuntimeManager(factory=manager.factory, storage_factory=manager.storage_factory)
        restored = await second.get("u", "locked")
        assert not restored.recovery_required and not restored.active
        assert [m["role"] for m in restored.messages] == ["user", "assistant"]
        again = await second.start("u", "locked", "continue")
        assert (await finished(again, again.replay_after))[-1]["status"] == "completed"
        assert len(again.messages) == 4
        await manager.shutdown()
        await second.shutdown()

    asyncio.run(scenario())


def test_native_background_cancel_on_shutdown():
    async def scenario():
        entered, stopped = asyncio.Event(), asyncio.Event()

        @tool
        async def slow_background() -> str:
            """Background work that must be cancelled at shutdown."""
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()
            return "unreachable"

        manager = manager_for(factory_for(OfflineModel(tools=("slow_background",)), tools=[slow_background],
                              background_tasks={"always": ["slow_background"], "wait_for_completion": True}),
                              shutdown_timeout=0.5)
        session = await manager.start("u", "background-cancel", "go")
        await asyncio.wait_for(entered.wait(), 3)
        await asyncio.wait_for(manager.shutdown(), 3)
        await asyncio.wait_for(stopped.wait(), 1)
        assert session.task.done()
        # cancel(cancel_background_tasks=True) cancels the task; an invocation that was only waiting for it returns
        # its natural stop reason (Agent.cancel).
        assert not session.recovery_required

    asyncio.run(scenario())


def test_factory_failure_is_terminal_and_releases_reservation():
    async def scenario():
        async def failure(**kwargs):
            raise ValueError("invalid provider config")

        manager = manager_for(failure)
        session = await manager.start("u", "bad-factory", "go")
        events = await finished(session)
        assert session.status == "failed"
        assert not session.active
        assert events[0]["error"]["message"] == "invalid provider config"
        assert not session.recovery_required
        manager.factory = session.factory = factory_for(OfflineModel())
        await manager.start("u", "bad-factory", "try again")
        await finished(session)
        assert session.status == "completed"
        assert (await manager.snapshot("u", "bad-factory"))["error"] is None
        await manager.shutdown()

    asyncio.run(scenario())


def test_a_chat_whose_agent_cannot_be_built_still_opens_and_says_why():
    async def scenario():
        first = manager_for(factory_for(OfflineModel()))
        await (await first.start("u", "unbuildable", "first", selection={"model_id": "offline"})).wait()
        await first.shutdown()

        async def failure(**kwargs):
            raise ValueError("Tool name 'telnyx_generate_prefab_ui' already exists.")

        second = PanelRuntimeManager(factory=failure, storage_factory=first.storage_factory)
        # Opening the chat reads the saved session; nothing is built, so nothing can fail.
        opened = await second.snapshot("u", "unbuildable")
        assert opened["status"] == "completed" and [m["role"] for m in opened["messages"]] == ["user", "assistant"]
        # The next message is accepted; its run ends with the build's own reason as an event.
        session = await second.start("u", "unbuildable", "?")
        events = await finished(session, session.replay_after)
        assert [event["type"] for event in events] == ["error", "run_finished"]
        assert events[0]["error"]["message"] == "Tool name 'telnyx_generate_prefab_ui' already exists."
        assert session.status == "failed" and [m["role"] for m in session.messages] == ["user", "assistant"]
        await second.shutdown()

    asyncio.run(scenario())


@pytest.mark.parametrize("failure_call", [1, 2])
def test_a_provider_outage_is_taken_over_until_the_provider_answers(failure_call):
    async def scenario():
        tool_calls = []

        @tool
        async def work() -> str:
            """Record a completed side effect."""
            tool_calls.append("done")
            return "done"

        down = [True]

        async def fail_while_down(count):
            # Down from ``failure_call`` on, for three more calls: each failure gets a fresh agent.
            if count >= failure_call + 3:
                down[0] = False
            if count >= failure_call and down[0]:
                raise RuntimeError("503 Service Unavailable")

        agents = []
        model = OfflineModel(tools=("work",), on_call=fail_while_down)
        manager = manager_for(factory_for(model, tools=[work], constructed=agents))
        session = await manager.start("u", "provider-failure", "go")
        events = await finished(session)
        assert session.status == "completed" and len(agents) == 4
        assert not [e for e in events if e["type"] == "error"]
        assert tool_calls == ["done"]  # Completed tool calls were not replayed.
        await manager.shutdown()

    asyncio.run(scenario())


@pytest.mark.parametrize("provider", ["mistral", "openai"])
@pytest.mark.parametrize("tool_count", [1, 2])
def test_browser_context_and_steering_survive_native_tool_roundtrip(monkeypatch, provider, tool_count):
    from agent.api.core import config as app_config
    from agent.api.core.panel_agent import build_model

    monkeypatch.setenv(f"{provider.upper()}_API_KEY", "offline-test-key")
    monkeypatch.setattr(app_config, f"{provider.upper()}_API_KEY", "offline-test-key", raising=False)
    model_ids = {"mistral": "mistral-large-latest", "openai": "gpt-5"}
    native_model = build_model(provider, model_ids[provider])

    async def scenario():
        requests = []

        class StrictModel(OfflineModel):
            async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
                original = copy.deepcopy(messages)
                # Native serialization of the SDK ContextInjector's per-call fold.
                formatted = native_model._format_request_messages(messages)
                assert messages == original
                requests.append((copy.deepcopy(messages), formatted))
                async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                    yield event

        model = StrictModel(tools=("work",) * tool_count)

        @tool
        async def work() -> str:
            """Queue steering while executing a tool."""
            await manager.steer("u", "context-order", "Be brief")
            return "done"

        manager = manager_for(factory_for(model, tools=[work]))
        session = await manager.start("u", "context-order", "go", request_context="Browser context: example.test")
        events = await finished(session)
        assert session.status == "completed", events
        assert len(requests) == 2
        # The steering message follows the whole tool-result turn as its own user message (Guide on
        # before_model_call), and the ContextInjector folds the browser context into that last user message.
        internal, formatted = requests[1]
        assert [next(iter(block)) for block in internal[-2]["content"]] == ["toolResult"] * tool_count
        last = internal[-1]["content"]
        assert last[0] == {"text": "[user] " + "\n\n".join(["Be brief"] * tool_count)}
        assert last[-1]["text"].strip() == "Browser context: example.test"
        replies = [m for m in formatted if m.get("type", m.get("role")) in ("tool", "function_call_output")]
        assert len(replies) == tool_count
        assert "Browser context: example.test" in json.dumps(formatted)
        non_injected = [b for m in session.messages for b in m["content"] if "injected" not in b]
        assert "Browser context: example.test" not in json.dumps(non_injected)
        assert all(record["status"] == "applied" for record in session.steering)
        await manager.shutdown()

    asyncio.run(scenario())


def test_context_and_steering_retry_remain_ephemeral():
    async def scenario():
        async def fail_once(count):
            if count == 2:
                raise ModelThrottledException("retry tool-result turn")

        model = OfflineModel(tools=("work",), on_call=fail_once)

        @tool
        async def work() -> str:
            """Queue direction before a retryable model call."""
            await manager.steer("u", "context-retry", "Be brief")
            return "done"

        manager = manager_for(factory_for(model, tools=[work],
            retry_strategy=ModelRetryStrategy(max_attempts=2, initial_delay=0, max_delay=0)))
        session = await manager.start("u", "context-retry", "go", request_context="Private browser context")
        events = await finished(session)
        assert session.status == "completed", events
        assert len(model.calls) == 3
        assert model.calls[1] == model.calls[2]
        assert model.calls[2][-1]["content"][0] == {"text": "[user] Be brief"}
        assert model.calls[2][-1]["content"][-1]["text"].strip() == "Private browser context"
        assert all("toolResult" in block for block in model.calls[2][-2]["content"])
        assert len([event for event in events if event["type"] == "steering_applied"]) == 1
        snap = await session.snapshot()
        assert "Private browser context" not in json.dumps([b for m in snap["messages"] for b in m["content"] if "injected" not in b])
        # The steering message reached the model once, through the retry, and the conversation keeps it.
        assert json.dumps(session.agent.messages).count("Be brief") == 1
        cursor = session.sequence
        await manager.start("u", "context-retry", "next")
        await finished(session, cursor)
        assert "Private browser context" not in json.dumps(model.calls[-1])
        # The previous turn's steering message stays in history once and is not re-injected into "next".
        assert json.dumps(model.calls[-1]).count("Be brief") == 1
        assert "Be brief" not in json.dumps(model.calls[-1][-1])
        await manager.shutdown()

    asyncio.run(scenario())


def test_live_result_serialization_preserves_nested_extras():
    class Answer(BaseModel):
        answer: str

    result = AgentResult(
        stop_reason="interrupt", message={"role": "assistant", "content": [{"text": "hello"}]},
        metrics=EventLoopMetrics(), state={"request": "state"},
        interrupts=[Interrupt("id", "name", {"question": "yes?"})],
        structured_output=Answer(answer="structured"),
    )
    payload = _wire(MultiAgentResult(results={"child": NodeResult(result=result)}))
    child = payload["results"]["child"]["result"]
    assert child["structured_output"] == {"answer": "structured"}
    assert child["interrupts"][0]["id"] == "id"
    assert "state" not in child
    assert "metrics" in child
    json.dumps(payload)


def test_simultaneous_same_session_start_has_one_constructor():
    async def scenario():
        agents = []
        entered, release = asyncio.Event(), asyncio.Event()
        manager = manager_for(factory_for(OfflineModel(entered=entered, release=release), constructed=agents))
        outcomes = await asyncio.gather(*(manager.start("u", "race", str(i)) for i in range(8)), return_exceptions=True)
        assert sum(isinstance(item, RuntimeConflict) for item in outcomes) == 7
        await asyncio.wait_for(entered.wait(), 3)
        assert len(agents) == 1
        release.set()
        session = next(item for item in outcomes if not isinstance(item, Exception))
        await session.wait()
        await manager.shutdown()

    asyncio.run(scenario())


def test_opening_a_chat_builds_its_agent_before_the_first_message():
    async def scenario():
        agents, selections = [], []
        built = factory_for(OfflineModel(), constructed=agents)
        fail_next = [True]

        async def factory(**kwargs):
            selections.append(kwargs["selection"])
            if fail_next.pop() if fail_next else False:
                raise ValueError("tool server refused")
            return await built(**kwargs)

        manager = manager_for(factory)
        # A build that fails as the chat opens is only logged; the message builds again.
        await manager.prepare("u", "open", selection={"model_id": "a"}, options={})
        session = await manager.get("u", "open")
        assert session is not None
        await asyncio.gather(session._startup, return_exceptions=True)
        assert session.agent is None and not agents
        # Opening it again builds the agent; the first message goes to the model on that same agent.
        await manager.prepare("u", "open", selection={"model_id": "a"}, options={})
        await session._startup
        assert len(agents) == 1 and session.agent is agents[0]
        await manager.start("u", "open", "first", selection={"model_id": "a"}, options={})
        await finished(session)
        assert len(agents) == 1 and session.status == "completed"

        # Another model picked before the first message: the chat's opening builds for it, and the message uses it.
        await manager.prepare("u", "switch", selection={"model_id": "a"}, options={})
        switch = await manager.get("u", "switch")
        assert switch is not None
        await switch._startup
        await manager.prepare("u", "switch", selection={"model_id": "b"}, options={})
        await switch._startup
        assert len(agents) == 3 and switch.agent is agents[2]
        await manager.start("u", "switch", "first", selection={"model_id": "b"}, options={})
        await finished(switch)
        assert len(agents) == 3 and selections[-1] == {"model_id": "b"}
        # Sent with a model other than the one it was opened with: the message builds for its own model.
        await manager.prepare("u", "late", selection={"model_id": "a"}, options={})
        late = await manager.get("u", "late")
        assert late is not None
        await late._startup
        await manager.start("u", "late", "first", selection={"model_id": "b"}, options={})
        await finished(late)
        assert len(agents) == 5 and late.agent is agents[4] and selections[-1] == {"model_id": "b"}
        await manager.shutdown()

    asyncio.run(scenario())


@pytest.mark.parametrize("typed_first", [True, False])
@pytest.mark.parametrize("ended", [True, False])
def test_a_typed_message_after_voice_knows_what_was_said(typed_first, ended):
    async def scenario():
        storage, model = InMemoryStorage(), OfflineModel()
        manager = PanelRuntimeManager(factory=factory_for(model), storage_factory=lambda _: storage)
        chosen = {"selection": {"model_id": "a"}, "options": {}}
        if typed_first:
            await finished(await manager.start("u", "chat", "typed first", **chosen))
        else:
            await manager.prepare("u", "chat", **chosen)
            await (await manager.get("u", "chat"))._startup
        await manager.spoken("u", "chat", ended=False)
        # As create_live_agent: an agent on the chat's own id and Strands session, saving what is said.
        voice = await asyncio.to_thread(Agent, model=OfflineModel(), agent_id=thread_agent_id("u"), callback_handler=None,
                                        session_manager=SnapshotSessionManager("chat", storage=storage))
        await voice.invoke_async("my dentist is on Friday")
        if ended:  # Otherwise the message comes before the voice socket is done closing.
            await manager.spoken("u", "chat", ended=True)
        await finished(await manager.start("u", "chat", "when is my dentist?", **chosen))
        heard = [block.get("text") for message in model.calls[-1] for block in message["content"]]
        assert "my dentist is on Friday" in heard and heard[-1] == "when is my dentist?"
        assert ("typed first" in heard) is typed_first
        await manager.shutdown()

    asyncio.run(scenario())


def test_an_agent_being_built_as_voice_ends_is_built_again_for_the_next_message():
    async def scenario():
        storage, model, agents = InMemoryStorage(), OfflineModel(), []
        restored, release = asyncio.Event(), asyncio.Event()
        build = factory_for(model, constructed=agents)

        async def factory(**kwargs):
            agent = await build(**kwargs)
            restored.set()
            await release.wait()
            return agent

        manager = PanelRuntimeManager(factory=factory, storage_factory=lambda _: storage)
        chosen = {"selection": {"model_id": "a"}, "options": {}}
        await manager.prepare("u", "chat", **chosen)
        await restored.wait()
        voice = await asyncio.to_thread(Agent, model=OfflineModel(), agent_id=thread_agent_id("u"), callback_handler=None,
                                        session_manager=SnapshotSessionManager("chat", storage=storage))
        await voice.invoke_async("my dentist is on Friday")
        await manager.spoken("u", "chat", ended=True)
        release.set()
        await finished(await manager.start("u", "chat", "when is my dentist?", **chosen))
        heard = [block.get("text") for message in model.calls[-1] for block in message["content"]]
        assert "my dentist is on Friday" in heard and len(agents) == 2
        await manager.shutdown()

    asyncio.run(scenario())


def test_a_chat_built_before_a_server_was_up_gets_its_tools_at_the_next_message(monkeypatch):
    async def scenario():
        servers, agents = [], []
        monkeypatch.setattr(panel_runtime, "connected_mcp_apps", lambda: list(servers))
        manager = manager_for(factory_for(OfflineModel(), constructed=agents))
        session = await manager.start("u", "s", "first", selection={"model_id": "a"}, options={})
        await finished(session)
        await manager.start("u", "s", "second", selection={"model_id": "a"}, options={})
        await finished(session)
        assert len(agents) == 1
        before = [message["role"] for message in session.agent.messages]
        # God's Eye View is up now: a new agent on the same Strands session, with the conversation so far.
        servers.append("globe")
        await manager.start("u", "s", "third", selection={"model_id": "a"}, options={})
        await finished(session)
        assert len(agents) == 2 and session.agent is agents[1]
        assert [message["role"] for message in session.agent.messages][:len(before)] == before
        assert len(session.agent.messages) > len(before)
        await manager.start("u", "s", "fourth", selection={"model_id": "a"}, options={})
        await finished(session)
        assert len(agents) == 2
        await manager.shutdown()

    asyncio.run(scenario())


def test_token_stream_never_writes_storage_and_baseline_precedes_model():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()
        writes = []

        class RecordingStorage(InMemoryStorage):
            async def write(self, key, data):
                writes.append((key, json.loads(data)))
                await super().write(key, data)

        storage = RecordingStorage()

        class Tokens(OfflineModel):
            async def stream(self, messages, *args, **kwargs):
                before = len(writes)
                yield {"messageStart": {"role": "assistant"}}
                for _ in range(400):
                    yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "token "}}}
                    assert len(writes) == before
                entered.set()
                await release.wait()
                yield {"contentBlockStop": {"contentBlockIndex": 0}}
                yield {"messageStop": {"stopReason": "end_turn"}}

        manager = PanelRuntimeManager(factory=factory_for(Tokens()), storage_factory=lambda _: storage, history_limit=500)
        session = await manager.start("u", "tokens", "go")
        await asyncio.wait_for(entered.wait(), 3)
        assert len([e for e in session._history if e["type"] == "text_delta"]) == 400
        assert session._retained_bytes == sum(session._event_sizes)
        # Running journal persists asynchronously without blocking model invocation or writing during token deltas.
        await session._flush_persist()
        assert len(writes) == 1 and writes[-1][1]["status"] == "running"
        release.set()
        await session.wait()
        # Native SnapshotSessionManager saves snapshot_latest once on AfterInvocationEvent, followed by the final journal.
        assert "snapshot_latest" in writes[-2][0]
        assert writes[-1][1]["status"] == "completed"
        await manager.shutdown()

    asyncio.run(scenario())


def test_native_model_retry_scope_and_throttle_dedup_after_successful_cycle():
    async def scenario():
        @tool
        async def work() -> str:
            """Provide a successful first cycle."""
            return "done"

        class RetryModel(OfflineModel):
            def __init__(self):
                super().__init__(tools=("work",))
                self.requests = 0

            async def stream(self, messages, *args, **kwargs):
                self.requests += 1
                if self.requests == 2:
                    yield {"messageStart": {"role": "assistant"}}
                    yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "discard draft"}}}
                    raise ModelThrottledException("offline throttle")
                async for event in super().stream(messages, *args, **kwargs):
                    if self.requests == 1 and "contentBlockStart" in event:
                        # First cycle text must never be attributed to the retried cycle.
                        yield {"contentBlockDelta": {"contentBlockIndex": 4, "delta": {"text": "retained first cycle"}}}
                        yield {"contentBlockStop": {"contentBlockIndex": 4}}
                    yield event

        model = RetryModel()
        manager = manager_for(factory_for(model, tools=[work], retry_strategy=ModelRetryStrategy(initial_delay=0)))
        session = await manager.start("u", "model-retry", "go")
        events = await finished(session)
        assert session.status == "completed", events
        retry = [event for event in events if event["type"] == "retry"]
        assert len(retry) == 1  # AfterModel + compatibility throttle are one retry.
        assert retry[0]["model_attempt"] == 1
        assert retry[0]["attempt"] == 2
        text = [event for event in events if event["type"] == "text_delta"]
        first, discarded, replacement = text
        assert first["cycle"] != discarded["cycle"]
        assert discarded["cycle"] == replacement["cycle"] == retry[0]["cycle"]
        assert discarded["model_attempt"] == 1
        assert replacement["model_attempt"] == 2
        reasoning = next(event for event in events if event["type"] == "reasoning_delta")
        assert reasoning["cycle"] == replacement["cycle"]
        assert reasoning["model_attempt"] == 2
        await manager.shutdown()

    asyncio.run(scenario())


def test_idle_steering_autostarts_once_preserving_ids_and_configuration():
    async def scenario():
        agents = []
        model = OfflineModel()
        manager = manager_for(factory_for(model, constructed=agents))
        session = await manager.start("u", "idle-steer", "go", selection={"model_id": "offline"}, options={"setting": 1})
        await session.wait()
        old_run = session.run_id
        cursor = session.sequence
        first, duplicate, second = await asyncio.gather(
            manager.steer("u", "idle-steer", "direction one", steering_id="one"),
            manager.steer("u", "idle-steer", "direction one", steering_id="one"),
            manager.steer("u", "idle-steer", "direction two", steering_id="two"),
        )
        assert first["id"] == duplicate["id"] == "one"
        assert second["id"] == "two"
        assert session.run_id != old_run
        await asyncio.wait_for(session.wait(), 3)
        assert len(model.calls) == 2
        assert len(agents) == 1
        assert session.options == {"setting": 1}
        assert "direction one" in json.dumps(model.calls[-1])
        assert "direction two" in json.dumps(model.calls[-1])
        events = [event async for event in session.events(cursor, run_id=session.run_id)]
        assert [e["id"] for e in events if e["type"] == "steering_applied"] == ["one", "two"]
        await manager.shutdown()

    asyncio.run(scenario())


def test_finishing_steering_is_admitted_after_native_stream_exits():
    async def scenario():
        model = OfflineModel()
        manager = manager_for(factory_for(model))
        session = await manager.start("u", "finish-steer", "go")
        original = session._drain_callbacks
        entered, release = asyncio.Event(), asyncio.Event()

        async def drain():
            if session.status == "finishing" and not entered.is_set():
                entered.set()
                await release.wait()
            await original()

        session._drain_callbacks = drain
        await asyncio.wait_for(entered.wait(), 3)
        old_task, old_run = session.task, session.run_id
        await manager.steer("u", "finish-steer", "finish arrival", steering_id="late")
        assert session.task is old_task
        assert len(model.calls) == 1
        release.set()
        await asyncio.wait_for(session.wait(), 3)
        assert session.run_id != old_run
        assert old_task.done()
        assert len(model.calls) == 2
        assert session.steering[0]["status"] == "applied"
        assert "finish arrival" in json.dumps(model.calls[-1])
        await manager.shutdown()

    asyncio.run(scenario())


def test_goal_background_and_queued_steering_native_combination():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()
        validations = []

        @tool
        async def background_work():
            """Wait for steering while executing as a native background task."""
            entered.set()
            yield {"progress": "working"}
            await release.wait()
            yield {"status": "success", "content": [{"text": "background combined done"}]}

        async def validate(response, agent):
            validations.append(response)
            return True if len(validations) > 1 else {"passed": False, "feedback": "goal correction"}

        model = OfflineModel(tools=("background_work",))
        goal = GoalLoop(goal=validate, max_attempts=3)
        manager = manager_for(factory_for(model, tools=[background_work], plugins=[goal],
                              background_tasks={"always": ["background_work"], "wait_for_completion": True}))
        session = await manager.start("u", "combined", "go")
        await asyncio.wait_for(entered.wait(), 3)
        await manager.steer("u", "combined", "queued combined direction", steering_id="combined-id")
        release.set()
        await asyncio.wait_for(session.wait(), 3)
        events = [e async for e in session.events()]
        assert session.status == "completed", events
        assert len(validations) >= 2
        assert any("goal correction" in json.dumps(call) for call in model.calls)
        assert any("queued combined direction" in json.dumps(call) for call in model.calls)
        assert len([e for e in events if e["type"] == "steering_applied"]) == 1
        assert "background combined done" in json.dumps(session.agent.messages)
        completions = [e for e in events if e["type"] == "background_event" and "tool_result" in e["event"]]
        assert len(completions) == 1
        await manager.shutdown()

    asyncio.run(scenario())


def test_checkpoint_goal_gate_leaves_late_steering_queued():
    async def scenario():
        tools_called = []

        @tool
        async def work() -> str:
            """Work behind a checkpoint."""
            tools_called.append(True)
            return "done"

        model = OfflineModel(tools=("work",))
        manager = None
        validations = 0

        async def validate(response, agent):
            nonlocal validations
            validations += 1
            if validations == 1:
                await manager.steer("u", "goal-checkpoint", "pause direction", steering_id="paused")
            return False

        goal = GoalLoop(goal=validate, max_attempts=2)
        manager = manager_for(factory_for(model, tools=[work], plugins=[goal], checkpointing=True))
        session = await manager.start("u", "goal-checkpoint", "go")
        await asyncio.wait_for(session.wait(), 3)
        assert session.status == "checkpointed"
        assert session.checkpoint["position"] == "after_model"
        assert session.steering[0]["status"] == "queued"
        assert len(model.calls) == 1
        assert tools_called == []
        await manager.start("u", "goal-checkpoint", action="resume")
        await asyncio.wait_for(session.wait(), 3)
        assert session.checkpoint["position"] == "after_tools"
        assert session.steering[0]["status"] == "queued"
        assert tools_called == [True]
        await manager.shutdown()

    asyncio.run(scenario())


def test_foreground_tool_task_callbacks_are_not_background_duplicates():
    async def scenario():
        @tool
        async def progress():
            """Stream identical foreground progress chunks."""
            for _ in range(2):
                yield {"progress": "same"}
            yield {"status": "success", "content": [{"text": "finished"}]}

        manager = manager_for(factory_for(OfflineModel(tools=("progress",)), tools=[progress]))
        session = await manager.start("u", "foreground-callback", "go")
        events = await finished(session)
        assert not any(e["type"] == "background_event" for e in events)
        assert len([e for e in events if e["type"] == "tool_progress" and e["data"] == {"progress": "same"}]) == 2
        assert len([e for e in events if e["type"] == "tool_result"]) == 1
        cursor = session.sequence
        use = {"toolUseId": "call-0", "name": "progress", "input": {}}
        # Explicit callbacks from separate tasks/threads must also be ignored.
        await asyncio.to_thread(session._callback, tool_stream_event={"tool_use": use, "data": "duplicate"})
        await session._drain_callbacks()
        assert session.sequence == cursor
        await manager.shutdown()

    asyncio.run(scenario())


def test_overflow_snapshot_can_attach_and_recover_canonical_completed_text():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()

        class ManyTokens(OfflineModel):
            async def stream(self, messages, *args, **kwargs):
                yield {"messageStart": {"role": "assistant"}}
                for _ in range(30):
                    yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "a"}}}
                entered.set()
                await release.wait()
                yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "last"}}}
                yield {"contentBlockStop": {"contentBlockIndex": 0}}
                yield {"messageStop": {"stopReason": "end_turn"}}

        manager = manager_for(factory_for(ManyTokens()), history_limit=4)
        session = await manager.start("u", "overflow-attach", "go")
        await asyncio.wait_for(entered.wait(), 3)
        snapshot = await manager.snapshot("u", "overflow-attach")
        assert snapshot["replay_status"] == "gap"
        assert snapshot["history_incomplete"]
        assert snapshot["messages"][0]["content"] == [{"text": "go"}]
        assert "a" * 30 not in json.dumps(snapshot["messages"])

        async def attach():
            return [e async for e in session.events(snapshot["replay_after"], run_id=session.run_id)]

        reader = asyncio.create_task(attach())
        await asyncio.sleep(0)
        release.set()
        events = await asyncio.wait_for(reader, 3)
        assert events[0]["type"] == "text_delta" and events[0]["data"] == "last"
        assert events[-1]["type"] == "run_finished"
        await session.wait()
        canonical = await session.snapshot()
        assert not canonical["history_incomplete"]
        assert "a" * 30 + "last" in json.dumps(canonical["messages"])
        await manager.shutdown()

    asyncio.run(scenario())


def test_per_tool_completion_arrives_before_sibling_and_has_no_callback_duplicate():
    async def scenario():
        waiting, release = asyncio.Event(), asyncio.Event()

        @tool
        async def fast() -> str:
            """Finish before the sibling tool."""
            return "fast result"

        @tool
        async def slow() -> str:
            """Hold the tool batch open."""
            waiting.set()
            await release.wait()
            return "slow result"

        manager = manager_for(factory_for(OfflineModel(tools=("fast", "slow")), tools=[fast, slow]))
        session = await manager.start("u", "individual-results", "go")
        await asyncio.wait_for(waiting.wait(), 3)

        async def until_fast():
            async for event in session.events(run_id=session.run_id):
                if event["type"] == "tool_result" and event["id"] == "call-0":
                    return event

        result = await asyncio.wait_for(until_fast(), 3)
        assert result["content"] == [{"text": "fast result"}]
        assert session.active
        assert not any(e["type"] == "tool_result" and e["id"] == "call-1" for e in session._history)
        release.set()
        events = await finished(session)
        assert len([e for e in events if e["type"] == "tool_result"]) == 2
        assert not any(e["type"] == "background_event" for e in events)
        await manager.shutdown()

    asyncio.run(scenario())


async def _fail(count):
    raise RuntimeError("503 Service Unavailable")


def _respawn_factory(models, agents, tools=()):
    """A factory that hands out models[i] in construction order and records the agents."""
    async def factory(*, user_id, session_id, selection, options, runtime_options):
        agent = await asyncio.to_thread(Agent, model=models[len(agents)],
                                        tools=list(tools), **runtime_options)
        agents.append(agent)
        return agent
    return factory


async def _until(predicate, timeout=20.0):
    """Poll until predicate holds."""
    deadline = time.monotonic() + timeout
    while not predicate():
        assert time.monotonic() < deadline, "expected condition was not reached"
        await asyncio.sleep(0.05)


class TimesOutOnce(OfflineModel):
    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        if not self.calls:
            self.calls.append(copy.deepcopy(messages))
            request = httpx.Request("POST", "https://api.example.test/v1/responses")
            try:
                raise httpx.ReadTimeout("timed out", request=request)
            except httpx.ReadTimeout as timeout:
                raise RuntimeError("provider call failed") from timeout
        async for event in super().stream(messages, tool_specs=tool_specs, system_prompt=system_prompt, **kwargs):
            yield event


def test_model_timeout_respawns_on_the_same_session():
    async def scenario():
        agents = []
        model = TimesOutOnce()
        manager = manager_for(factory_for(model, constructed=agents))
        session = await manager.start("u", "s", "slow provider")
        events = await finished(session)
        assert session.status == "completed" and len(agents) == 2
        assert not [e for e in events if e["type"] == "error"]
        assert "[recovery]" not in _injected_text(model)
        await manager.shutdown()

    asyncio.run(scenario())


def test_any_provider_failure_respawns_on_the_same_session():
    async def scenario():
        agents = []

        async def fail_once(count):
            if count == 1:
                raise RuntimeError("503 Service Unavailable")

        model = OfflineModel(on_call=fail_once)
        manager = manager_for(factory_for(model, constructed=agents))
        session = await manager.start("u", "provider-503", "go")
        events = await finished(session)
        assert session.status == "completed" and len(agents) == 2
        assert not [e for e in events if e["type"] == "error"]
        assert "[recovery]" not in _injected_text(model)
        # The fresh agent's first call is told why the last one stopped, once.
        assert describe(RuntimeError("503 Service Unavailable")) in _injected_text(model)
        assert json.dumps(model.calls).count("Why it stopped") == 1
        stored = [block["injected"]["source"] for message in agents[1].messages for block in message["content"]
                  if "injected" in block]
        assert stored == [FAILURE_NOTE_INJECTOR]
        await manager.shutdown()

    asyncio.run(scenario())


def test_timeouts_are_recognised_through_the_cause_chain():
    request = httpx.Request("GET", "https://api.example.test")
    try:
        raise RuntimeError("APITimeoutError") from httpx.ConnectTimeout("slow", request=request)
    except RuntimeError as wrapped:
        assert is_model_timeout(wrapped)
    deadline = grpc.aio.AioRpcError(grpc.StatusCode.DEADLINE_EXCEEDED, grpc.aio.Metadata(), grpc.aio.Metadata(), "late")
    assert is_model_timeout(deadline)
    assert is_model_timeout(TimeoutError())
    assert not is_model_timeout(ValueError("bad request"))
    assert not is_model_timeout(
        grpc.aio.AioRpcError(grpc.StatusCode.INVALID_ARGUMENT, grpc.aio.Metadata(), grpc.aio.Metadata(), "bad"))
    strategy = TimeoutRetryStrategy()
    assert strategy.is_retryable(deadline) and strategy.is_retryable(ModelThrottledException("slow down"))
    assert not strategy.is_retryable(ValueError("bad request"))


def test_takeovers_continue_until_the_run_finishes():
    async def scenario():
        agents = []
        models = [*(OfflineModel(on_call=_fail) for _ in range(4)), OfflineModel()]
        manager = manager_for(_respawn_factory(models, agents))
        session = await manager.start("u", "s", "keep going", selection={"model_id": "offline"})
        events = await finished(session)
        assert events[-1]["status"] == "completed" and len(agents) == 5
        assert not [e for e in events if e["type"] == "error"]
        assert session.recoveries == 4
        await manager.shutdown()

    asyncio.run(scenario())


def test_replaced_agents_leave_memory():
    """Each failure's traceback once held its agent and the failure before it, so a chat that kept starting over filled the server."""
    async def scenario():
        agents = []
        models = [*(OfflineModel(on_call=_fail) for _ in range(6)), OfflineModel()]

        async def factory(*, user_id, session_id, selection, options, runtime_options):
            agent = await asyncio.to_thread(Agent, model=models[len(agents)], **runtime_options)
            agents.append(weakref.ref(agent))
            return agent

        manager = manager_for(factory)
        session = await manager.start("u", "s", "keep going", selection={"model_id": "offline"})
        await finished(session)
        gc.collect()
        assert len(agents) == 7 and not any(agent() for agent in agents[:4])
        await manager.shutdown()

    asyncio.run(scenario())


def test_an_interrupted_run_stopped_before_its_agent_is_built_is_cancelled():
    async def scenario():
        storage = InMemoryStorage()
        first = PanelRuntimeManager(factory=factory_for(OfflineModel(release=asyncio.Event())), storage_factory=lambda user: storage,
                                    shutdown_timeout=0.05)
        session = await first.start("u", "s", "hi", selection={"model_id": "offline"})
        await _until(lambda: session.status == "running")
        await first.shutdown()
        built = []
        second = PanelRuntimeManager(factory=factory_for(OfflineModel(), constructed=built), storage_factory=lambda user: storage)
        await second.cancel("u", "s")
        session = await second.get("u", "s")
        await session.wait()
        assert session.status == "cancelled" and not built
        await second.shutdown()

    asyncio.run(scenario())


def test_a_silent_model_call_is_never_cut_off():
    async def scenario():
        agents = []
        release = asyncio.Event()
        quiet = OfflineModel(release=release)  # sends nothing until released
        manager = manager_for(_respawn_factory([quiet], agents))
        session = await manager.start("u", "s", "think hard", selection={"model_id": "offline"})
        await asyncio.sleep(1.5)
        assert session.active and session.status == "running" and len(agents) == 1
        release.set()
        events = await finished(session)
        assert events[-1]["status"] == "completed" and len(agents) == 1
        assert not [e for e in events if e["type"] in ("error", "retry")]
        await manager.shutdown()

    asyncio.run(scenario())


def test_agent_polls_and_cancels_hung_background_tool_and_persists_through_runtime():
    """Through PanelRuntimeManager, an agent launches an async background tool that hangs, polls it via native
    strands_manage_background_task(mode='list'|'get'), cancels it via mode='cancel', and persists to completion."""
    import re
    from strands.types.tools import ToolContext

    async def scenario():
        started = asyncio.Event()
        cancelled = asyncio.Event()

        @tool(context=True)
        async def hung_scrape(url: str, tool_context: ToolContext) -> str:
            """Simulate a hanging external tool."""
            del url
            started.set()
            try:
                while not tool_context.cancel_signal.is_set():
                    await asyncio.sleep(0.01)
            finally:
                cancelled.set()
            return "never"

        @tool
        def fallback_lookup() -> str:
            """Reliable fallback tool."""
            return "recovered-fact"

        class PollingPersistenceModel(Model):
            def get_config(self):
                return {"model_id": "offline", "stateful": False}

            def update_config(self, **kwargs):
                pass

            async def structured_output(self, *args, **kwargs):
                raise NotImplementedError
                yield

            async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
                uses = [
                    b["toolUse"]
                    for m in messages
                    if m.get("role") == "assistant"
                    for b in m.get("content") or ()
                    if "toolUse" in b
                ]
                called = [u["name"] for u in uses]
                task_id = ""
                for m in messages:
                    for b in m.get("content") or ():
                        for item in (b.get("toolResult") or {}).get("content") or ():
                            match = re.search(r"Task ID:\s*([0-9a-fA-F-]+)", item.get("text", ""))
                            if match:
                                task_id = match.group(1)

                next_use = None
                if not called:
                    next_use = ("u-scrape", "hung_scrape", {"url": "https://dead.example", "_background_execution": True})
                else:
                    assert task_id
                    await asyncio.wait_for(started.wait(), timeout=2.0)
                    explicit_modes = [
                        u["input"].get("mode")
                        for u in uses
                        if u["name"] == "strands_manage_background_task" and u["toolUseId"] != task_id
                    ]
                    if "list" not in explicit_modes:
                        next_use = ("u-list", "strands_manage_background_task", {"mode": "list"})
                    elif "get" not in explicit_modes:
                        next_use = ("u-get", "strands_manage_background_task", {"mode": "get", "task_id": task_id})
                    elif "cancel" not in explicit_modes:
                        next_use = ("u-cancel", "strands_manage_background_task", {"mode": "cancel", "task_id": task_id})
                    elif "fallback_lookup" not in called:
                        next_use = ("u-fallback", "fallback_lookup", {})
                    elif not any(u["name"] == "strands_manage_background_task" and u["toolUseId"] == task_id for u in uses):
                        next_use = None

                yield {"messageStart": {"role": "assistant"}}
                if next_use is not None:
                    uid, name, inp = next_use
                    yield {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": uid, "name": name}}}}
                    yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps(inp)}}}}
                    yield {"contentBlockStop": {"contentBlockIndex": 0}}
                    yield {"messageStop": {"stopReason": "tool_use"}}
                else:
                    text = "Persisted with recovered-fact" if "fallback_lookup" in called else "Waiting for cancellation"
                    yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": text}}}
                    yield {"contentBlockStop": {"contentBlockIndex": 0}}
                    yield {"messageStop": {"stopReason": "end_turn"}}
                yield {"metadata": {"usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2}, "metrics": {"latencyMs": 1}}}

        manager = manager_for(
            factory_for(
                PollingPersistenceModel(),
                tools=[hung_scrape, fallback_lookup],
                background_tasks={"agentic": ["*"], "wait_for_completion": True},
            ),
        )
        session = await manager.start("u", "persist-session", "scrape or recover")
        events = await finished(session)
        assert session.status == "completed", events
        assert cancelled.is_set()
        assert any(e["type"] == "text_delta" and "Persisted with recovered-fact" in e["data"] for e in events)
        snap = await manager.snapshot("u", "persist-session")
        assert "cancelled" in json.dumps(snap["messages"])
        assert "recovered-fact" in json.dumps(snap["messages"])
        await manager.shutdown()

    asyncio.run(scenario())


class CitingModel(OfflineModel):
    """Streams the way strands_xai's xAIModel does: text, a citation block, then metadata with serverToolCalls."""

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockStart": {"start": {}}}
        yield {"contentBlockDelta": {"delta": {"text": "answer"}}}
        yield {"contentBlockStop": {}}
        yield {"contentBlockStart": {"start": {}}}
        yield {"contentBlockDelta": {"delta": {"citation": {"title": "1", "location": {"web": {"url": "https://a.example"}}}}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "end_turn"}}
        yield {"metadata": {"usage": {"inputTokens": 3, "outputTokens": 2, "totalTokens": 5}, "metrics": {"latencyMs": 1},
                            "serverToolCalls": [{"id": "x1", "name": "web_search", "arguments": "{\"query\":\"ren\"}"}]}}


def test_strands_citation_and_metadata_events_pass_through_as_they_are():
    async def scenario():
        manager = manager_for(factory_for(CitingModel()))
        session = await manager.start("u", "s", "hi")
        events = await finished(session)
        citations = [event["citation"] for event in events if event["type"] == "citation"]
        assert citations == [{"title": "1", "location": {"web": {"url": "https://a.example"}}}]
        metadata = [event["metadata"] for event in events if event["type"] == "metadata"]
        assert metadata[-1]["serverToolCalls"] == [{"id": "x1", "name": "web_search", "arguments": "{\"query\":\"ren\"}"}]
        await manager.shutdown()

    asyncio.run(scenario())


def test_the_running_tool_fixer_takes_a_message_until_its_repair_ends():
    from agent.api.core.user_steering import FIXER_NAME

    async def scenario():
        manager = manager_for(factory_for(OfflineModel()))
        session = await manager.start("u", "s", "hello", selection={"model_id": "offline", "provider": "test"})
        await finished(session)
        with pytest.raises(RuntimeConflict, match="not running"):
            await manager.steer("u", "s", "look at the timeout", agent=FIXER_NAME)
        await session.repair_event({"revision": "r1", "tool_name": "flaky", "investigating": {"count": 2}})
        assert FIXER_NAME in session.running_children()
        record = await manager.steer("u", "s", "look at the timeout", agent=FIXER_NAME)
        assert record["status"] == "queued" and record["agent"] == FIXER_NAME
        await session.repair_event({"revision": "r1", "tool_name": "flaky", "ready": {"status": "failed"}})
        assert FIXER_NAME not in session.running_children()
        assert [item["status"] for item in session.steering if item["id"] == record["id"]] == ["expired"]

    asyncio.run(scenario())
