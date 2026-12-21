"""Mistral on ``RonMistralModel(MistralModel)`` and OpenAI on Strands' ``OpenAIResponsesModel``."""

import copy

import pytest
from strands.models.mistral import MistralModel
from strands.models.openai_responses import OpenAIResponsesModel

from agent.api.core import config as app_config
from agent.api.core.panel_agent import RonMistralModel, build_model


def test_mistral_runs_on_ron_mistral_model(monkeypatch):
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "offline-test-key")
    monkeypatch.setenv("MISTRAL_API_KEY", "offline-test-key")
    model = build_model("mistral", "deepseek-v4-1-flash-1017", reasoning_effort="high")
    assert type(model) is RonMistralModel
    assert isinstance(model, MistralModel)
    assert model.config["model_id"] == "deepseek-v4-1-flash-1017"
    request = model.format_request([{"role": "user", "content": [{"text": "Hello"}]}])
    assert request["reasoning_effort"] == "high"


@pytest.mark.parametrize("tool_count", [1, 2])
def test_mistral_normalizes_tool_ids_without_mutating_messages(monkeypatch, tool_count):
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "offline-test-key")
    monkeypatch.setenv("MISTRAL_API_KEY", "offline-test-key")
    model = build_model("mistral", "zai-glm-5-4")
    assert type(model) is RonMistralModel
    raw_ids = ["Keep12345" if i == 0 else f"long-tool-call-id-{i}" for i in range(tool_count)]
    messages = [
        {"role": "user", "content": [{"text": "Check"}]},
        {"role": "assistant", "content": [
            {"toolUse": {"toolUseId": raw_id, "name": "inspect", "input": {}}}
            for raw_id in raw_ids
        ]},
        {"role": "user", "content": [
            {"toolResult": {"toolUseId": raw_id, "content": [{"text": "done"}], "status": "success"}}
            for raw_id in raw_ids
        ]},
        {"role": "user", "content": [{"text": "Browser context and steering"}]},
    ]
    original = copy.deepcopy(messages)
    formatted = model._format_request_messages(messages)
    assistant_msg = next(m for m in formatted if m.get("role") == "assistant")
    tool_msgs = [m for m in formatted if m.get("role") == "tool"]
    call_ids = [tc["id"] for tc in assistant_msg["tool_calls"]]
    assert len(call_ids) == tool_count
    assert all(len(cid) == 9 and cid.isascii() and cid.isalnum() for cid in call_ids)
    assert len(set(call_ids)) == tool_count
    if tool_count >= 1:
        assert call_ids[0] == "Keep12345"
    assert [m["tool_call_id"] for m in tool_msgs] == call_ids
    assert all(m["name"] == "inspect" for m in tool_msgs)
    assert formatted[-1]["role"] == "user"
    assert messages == original


@pytest.mark.parametrize(("provider", "model_id"), [("openai", "gpt-5")])
@pytest.mark.parametrize("tool_count", [1, 2])
def test_responses_function_outputs_precede_injected_context(monkeypatch, provider, model_id, tool_count):
    monkeypatch.setattr(app_config, f"{provider.upper()}_API_KEY", "offline-test-key", raising=False)
    monkeypatch.setenv(f"{provider.upper()}_API_KEY", "offline-test-key")
    model = build_model(provider, model_id)
    messages = [
        {"role": "user", "content": [{"text": "Check"}]},
        {"role": "assistant", "content": [
            {"toolUse": {"toolUseId": f"call{i}", "name": "inspect", "input": {}}}
            for i in range(tool_count)
        ]},
        {"role": "user", "content": [
            {"toolResult": {"toolUseId": f"call{i}", "content": [{"text": "done"}], "status": "success"}}
            for i in range(tool_count)
        ]},
        {"role": "user", "content": [{"text": "Browser context and steering"}]},
    ]
    original = copy.deepcopy(messages)
    assert type(model) is OpenAIResponsesModel
    formatted = model._format_request_messages(messages)
    assert [m.get("type", m.get("role")) for m in formatted] == [
        "user", *(["function_call"] * tool_count), *(["function_call_output"] * tool_count), "user",
    ]
    assert messages == original
