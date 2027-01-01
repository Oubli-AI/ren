"""When a provider refuses, the next one from A to Z with an API key goes on (Tim, 2026-12-27). Offline."""

import asyncio
import json

import anthropic
import grpc
import grpc.aio
import httpx
import openai
import pytest
from google.genai import errors as gemini
from strands import Agent
from strands.types.exceptions import ModelThrottledException

from agent.api.core import panel_agent
from agent.api.core.next_provider import LABELS, drop_private_state, next_selection, providers_from, refused, routed
from agent.tests.test_panel_runtime import OfflineModel, finished, manager_for

NO_CREDIT = "Your prepayment credits are depleted."


def no_credit(code: int = 402) -> gemini.ClientError:
    return gemini.ClientError(code, {"error": {"message": NO_CREDIT, "status": "FAILED"}})


def status(code: int) -> openai.APIStatusError:
    return openai.APIStatusError("said no", response=httpx.Response(code, request=httpx.Request("POST", "https://a.test")), body=None)


@pytest.fixture
def keys(monkeypatch: pytest.MonkeyPatch):
    """Which providers have a key."""
    def use(*names: str) -> None:
        monkeypatch.delenv("RON_CHAT_PROVIDERS", raising=False)
        monkeypatch.setattr(panel_agent, "provider_api_key", lambda name: "key" if name in names else None)
        monkeypatch.setattr(panel_agent, "provider_default_model", lambda name: f"{name}-default")
    return use


class Refuses(OfflineModel):
    def __init__(self, error: Exception):
        super().__init__()
        self.error = error

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.calls.append(messages)
        raise self.error
        yield


def providers(models: dict, built: list):
    """A chat's agent factory: the model of the provider it is asked for."""
    async def factory(*, user_id, session_id, selection, options, runtime_options):
        built.append(selection["provider"])
        return await asyncio.to_thread(Agent, model=models[selection["provider"]], **runtime_options)
    return factory


def test_what_counts_as_a_refusal():
    def rpc(code):
        return grpc.aio.AioRpcError(code, grpc.aio.Metadata(), grpc.aio.Metadata(), "no credits")

    for error in (no_credit(), no_credit(429), *(status(code) for code in (400, 401, 402, 403, 404, 429)),
                  anthropic.APIStatusError("low", response=httpx.Response(400, request=httpx.Request("POST", "https://a.test")), body=None),
                  rpc(grpc.StatusCode.PERMISSION_DENIED), rpc(grpc.StatusCode.RESOURCE_EXHAUSTED), ModelThrottledException("rate limit")):
        assert refused(error), error
        wrapped = RuntimeError("event loop")
        wrapped.__cause__ = error
        assert refused(wrapped)
    busy = ModelThrottledException("busy")
    busy.__cause__ = gemini.ServerError(503, {"error": {"message": "busy"}})
    for error in (None, busy, status(408), status(500), status(503), rpc(grpc.StatusCode.UNAVAILABLE),
                  rpc(grpc.StatusCode.DEADLINE_EXCEEDED), TimeoutError(), RuntimeError("connection lost"), ValueError("402")):
        assert not refused(error), error


def test_the_order_is_a_to_z_and_round_again(keys):
    keys(*panel_agent.PROVIDERS)
    assert set(LABELS) == set(panel_agent.PROVIDERS)
    assert providers_from("gemini") == ["mistral", "nim", "openai", "telnyx", "xai", "anthropic", "deepseek"]
    keys("deepseek", "gemini", "xai")
    assert providers_from("gemini") == ["xai", "deepseek"]
    assert next_selection("gemini", {"gemini": ""}) == {"provider": "xai", "model_id": "xai-default", "reasoning_effort": None}
    assert next_selection("xai", {"gemini": "", "xai": ""})["provider"] == "deepseek"
    assert next_selection("deepseek", {"gemini": "", "xai": "", "deepseek": ""}) is None


def test_a_chat_goes_on_with_the_next_provider_and_says_so(keys):
    """Dec 26: Gemini answered 402 and the chat was restarted on Gemini every 9 seconds."""
    keys("gemini", "mistral", "xai")

    async def scenario():
        models = {"gemini": Refuses(no_credit()), "mistral": OfflineModel(), "xai": OfflineModel()}
        built = []
        manager = manager_for(providers(models, built))
        pick = {"provider": "gemini", "model_id": "gemini-4-hydrogen", "reasoning_effort": "high"}
        session = await manager.start("u", "s", "hello", selection=pick)
        events = await finished(session)
        assert session.status == "completed" and built == ["gemini", "mistral"]
        assert len(models["gemini"].calls) == 1 and len(models["mistral"].calls) == 1 and not models["xai"].calls
        assert "hello" in json.dumps(models["mistral"].calls[0])
        shown = [event for event in events if event["type"] == "retry"]
        assert len(shown) == 1 and not shown[0].get("silent")
        assert shown[0]["reason"] == f"Gemini refused the request ({NO_CREDIT}). Mistral goes on with mistral-default."
        assert not [event for event in events if event["type"] == "error"]
        # The chat keeps the user's own pick, and the next message tries it first.
        assert session.selection == pick
        await finished(await manager.start("u", "s", "again"), after=session.replay_after)
        assert built == ["gemini", "mistral", "gemini", "mistral"] and len(models["gemini"].calls) == 2
        sent = json.dumps(models["mistral"].calls[1])
        assert all(text in sent for text in ("hello", "answer", "again")), "the conversation carries over"
        await manager.shutdown()

    asyncio.run(scenario())


def test_once_every_provider_has_refused_the_run_ends_and_says_why(keys):
    keys("anthropic", "gemini", "xai")

    async def scenario():
        models = {"anthropic": Refuses(status(400)), "gemini": Refuses(no_credit()), "xai": Refuses(status(403))}
        built = []
        manager = manager_for(providers(models, built))
        session = await manager.start("u", "s", "hello", selection={"provider": "gemini", "model_id": "g"})
        events = await finished(session)
        assert built == ["gemini", "xai", "anthropic"] and all(len(model.calls) == 1 for model in models.values())
        said = next(event for event in events if event["type"] == "error")["error"]["message"]
        assert session.status == "failed" and all(text in said for text in (f"Gemini: {NO_CREDIT}", "xAI: said no", "Anthropic: said no"))
        await manager.shutdown()

    asyncio.run(scenario())


def test_another_failure_still_restarts_on_the_same_provider(keys):
    keys("gemini", "mistral", "xai")

    async def scenario():
        async def busy_three_times(count):
            if count <= 3:
                raise RuntimeError("503 Service Unavailable")

        models = {"gemini": Refuses(no_credit()), "mistral": OfflineModel(on_call=busy_three_times)}
        built = []
        manager = manager_for(providers(models, built))
        session = await manager.start("u", "s", "hello", selection={"provider": "gemini", "model_id": "g"})
        await finished(session)
        assert session.status == "completed" and built == ["gemini", *["mistral"] * 4]
        assert len(models["gemini"].calls) == 1, "a restart doesn't go back to the provider that refused"
        await manager.shutdown()

    asyncio.run(scenario())


def test_groks_private_copy_stays_behind():
    grok, claude = {"reasoningContent": {"redactedContent": b"<XAI_STATE>"}}, {
        "reasoningContent": {"redactedContent": b"x", "providerData": {"provider": "anthropic"}}}
    agent = Agent(model=OfflineModel(), callback_handler=None, messages=[
        {"role": "user", "content": [{"text": "hi"}]},
        {"role": "assistant", "content": [{"text": "found it"}, grok]}, {"role": "assistant", "content": [claude]}])
    drop_private_state(agent)
    assert [message["content"] for message in agent.messages] == [[{"text": "hi"}], [{"text": "found it"}], [claude]]


def test_an_agent_that_runs_once_goes_through_strands_model_router(keys, monkeypatch):
    keys("gemini", "mistral", "xai")
    models = {"mistral": Refuses(status(401)), "xai": OfflineModel()}
    monkeypatch.setattr(panel_agent, "build_model", lambda name, model_id, **options: models[name])
    first = Refuses(no_credit())
    result = asyncio.run(Agent(model=routed(first, "gemini"), callback_handler=None).invoke_async("hi"))
    assert str(result).strip() == "answer"
    assert [len(model.calls) for model in (first, models["mistral"], models["xai"])] == [1, 1, 1]
    # Any other failure stays where it was: it surfaces, and no other provider is asked.
    models.update(mistral=OfflineModel(), xai=OfflineModel())
    with pytest.raises(Exception, match="connection lost"):
        asyncio.run(Agent(model=routed(Refuses(RuntimeError("connection lost")), "gemini"), callback_handler=None).invoke_async("hi"))
    assert not models["mistral"].calls and not models["xai"].calls


def test_a_refusal_is_not_tried_again_on_the_same_provider():
    from agent.api.core.web_tools import AnyModelFailure

    strategy = AnyModelFailure()
    assert not strategy.is_retryable(no_credit()) and not strategy.is_retryable(status(401))
    assert strategy.is_retryable(ModelThrottledException("slow down")) and strategy.is_retryable(RuntimeError("503"))
