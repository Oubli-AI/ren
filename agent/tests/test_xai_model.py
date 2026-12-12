"""Native xAI (Grok) model integration via plain ``strands_xai.xAIModel``."""

from __future__ import annotations

import pytest
from strands_xai import xAIModel

from agent.api.core import config as app_config
from agent.api.core import panel_agent


def test_xai_build_model_returns_plain_native_xai_model(monkeypatch):
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")
    monkeypatch.setattr(panel_agent, "XAI_NATIVE_TOOLS_ENABLED", False)

    model = panel_agent.build_model("xai", "grok-4.7", "high", session_id="sess-123")
    assert type(model) is xAIModel
    assert model.config["model_id"] == "xai/grok-4.7"
    assert model.config["reasoning_effort"] == "high"
    assert model.config["params"] == {"conversation_id": "sess-123"}


def test_xai_build_model_wires_native_hosted_tools_and_citations(monkeypatch):
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")
    monkeypatch.setattr(panel_agent, "XAI_NATIVE_TOOLS_ENABLED", True)

    model = panel_agent.build_model("xai", "grok-4.6", hosted_tools=True)
    assert type(model) is xAIModel
    assert model.config["use_encrypted_content"] is True
    assert len(model.config["xai_tools"]) >= 3
    assert model.config["include"] == ["inline_citations", "web_search_call_output", "x_search_call_output", "verbose_streaming"]

    without_hosted = panel_agent.build_model("xai", "grok-4.6", hosted_tools=False)
    assert type(without_hosted) is xAIModel
    assert "xai_tools" not in without_hosted.config


def test_xai_build_model_validates_efforts(monkeypatch):
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")
    monkeypatch.setattr(panel_agent, "XAI_NATIVE_TOOLS_ENABLED", False)

    with pytest.raises(ValueError, match="xhigh"):
        panel_agent.build_model("xai", "grok-4.5", "xhigh")
    with pytest.raises(ValueError, match="rejects the parameter"):
        panel_agent.build_model("xai", "grok-build-0.1", "high")
    model = panel_agent.build_model("xai", "grok-4.6", "xhigh")
    assert type(model) is xAIModel
    assert model.config["reasoning_effort"] == "xhigh"
