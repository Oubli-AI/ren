"""Mistral and OpenAI on Strands' own OpenAIResponsesModel: request formatting via the plain SDK model."""

import copy

import pytest
from strands.models.openai_responses import OpenAIResponsesModel

from agent.api.core import config as app_config
from agent.api.core.panel_agent import build_model


def test_mistral_runs_on_strands_responses_model(monkeypatch):
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "offline-test-key")
    monkeypatch.setenv("MISTRAL_API_KEY", "offline-test-key")
    model = build_model("mistral", "deepseek-v4-1-flash-1017")
    assert type(model) is OpenAIResponsesModel
    assert model.client_args["base_url"] == "https://api.mistral.ai/v1"
    assert model.config["model_id"] == "deepseek-v4-1-flash-1017"
    assert model.config["stateful"] is False


@pytest.mark.parametrize(("provider", "model_id"), [("openai", "gpt-5"), ("mistral", "zai-glm-5-4")])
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
