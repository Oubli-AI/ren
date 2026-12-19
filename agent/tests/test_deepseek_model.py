"""Offline tests for the direct DeepSeek provider (OpenAIResponsesModel, stateful=False)."""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient
from strands.models.openai_responses import OpenAIResponsesModel

from agent.api.core import config as app_config
from agent.api.core import context_windows, panel_agent
from agent.api.core import media_capabilities as caps
from agent.api.core import media_understanding as media
from agent.api.core.search_agent import resolve_search_effort
from agent.api.main import app

client = TestClient(app)


def test_deepseek_build_model_uses_stateless_responses_and_no_caps(monkeypatch) -> None:
    monkeypatch.setattr(app_config, "DEEPSEEK_API_KEY", "offline-deepseek-key")
    model = panel_agent.build_model("deepseek", "deepseek-flash")

    assert type(model) is OpenAIResponsesModel
    assert model.config["model_id"] == "deepseek-flash"
    assert model.config["stateful"] is False
    assert model.config["cache_config"] is None
    assert model.client_args["base_url"] == "https://api.deepseek.com"
    params = model.config.get("params") or {}
    assert "max_output_tokens" not in params
    assert "max_tokens" not in params
    assert model.config.get("context_window_limit") == 1_048_576
    assert context_windows.provider_context_window("deepseek", "deepseek-flash") == 1_048_576
    assert context_windows.cached_context_window("deepseek", "deepseek-v4-pro") == 1_048_576


def test_deepseek_thinking_stays_on_and_forbids_none_and_minimal(monkeypatch) -> None:
    monkeypatch.setattr(app_config, "DEEPSEEK_API_KEY", "offline-deepseek-key")
    monkeypatch.setattr(
        panel_agent,
        "_DEEPSEEK_CARDS",
        {"deepseek-flash": {"id": "deepseek-flash", "supported_reasoning_efforts": ["none", "minimal", "low", "high", "max"]}},
    )

    assert panel_agent.DEEPSEEK_REASONING_EFFORTS == ("low", "high", "max")
    assert panel_agent.deepseek_reasoning_efforts("deepseek-flash") == ("low", "high", "max")

    for forbidden in ("none", "minimal", "NONE", "Minimal"):
        with pytest.raises(ValueError, match="thinking must remain ON|forbidden"):
            panel_agent.build_model("deepseek", "deepseek-flash", forbidden)

    for effort in ("low", "high", "max"):
        built = panel_agent.build_model("deepseek", "deepseek-flash", effort)
        assert built.config["params"]["reasoning"] == {"effort": effort}

    res = client.get("/models/deepseek-flash/efforts?provider=deepseek")
    assert res.status_code == 200
    assert res.json() == {"model": "deepseek-flash", "provider": "deepseek", "efforts": ["low", "high", "max"]}

    for level in ("fast", "low", "medium", "high", "xhigh"):
        resolved = resolve_search_effort("deepseek", "deepseek-flash", level)
        assert resolved in ("low", "high", "max")


def test_infer_provider_keeps_telnyx_deepseek_ai_separate_from_direct_deepseek() -> None:
    assert panel_agent.infer_provider("deepseek-ai/DeepSeek-V4.1-Flash") == "telnyx"
    assert panel_agent.infer_provider("deepseek-ai/deepseek-v4") == "telnyx"
    assert panel_agent.infer_provider("deepseek-flash") == "deepseek"
    assert panel_agent.infer_provider("deepseek-v4-pro") == "deepseek"


def test_deepseek_media_capabilities_flash_vs_v4_pro_and_no_inline_pdf(monkeypatch) -> None:
    monkeypatch.setattr(caps, "_catalogues", {})
    monkeypatch.setattr(app_config, "DEEPSEEK_API_KEY", "")

    flash = caps.media_capability("deepseek", "deepseek-flash")
    assert flash.known is True
    assert flash.inputs == frozenset({"image"})
    assert "document" not in flash.inputs
    assert flash.tool_result_images is True
    assert caps.cached_accepted_mime_types("deepseek", "deepseek-flash") == ("image/*",)
    assert [t.tool_name for t in media.media_tools(lambda: None, provider="deepseek", model_id="deepseek-flash")] == [
        "view_media"
    ]

    pro = caps.media_capability("deepseek", "deepseek-v4-pro")
    assert pro.known is True
    assert pro.inputs == frozenset()
    assert pro.tool_result_images is False
    assert caps.cached_accepted_mime_types("deepseek", "deepseek-v4-pro") == ()
    assert [t.tool_name for t in media.media_tools(lambda: None, provider="deepseek", model_id="deepseek-v4-pro")] == [
        "understand_media"
    ]

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "data": [
                    {"id": "deepseek-flash", "input_modalities": ["text", "image", "document"]},
                    {"id": "deepseek-v4-pro", "input_modalities": ["text", "document"]},
                ]
            },
        )

    monkeypatch.setattr(app_config, "DEEPSEEK_API_KEY", "offline-deepseek-key")
    monkeypatch.setattr(caps, "_catalogues", {})
    monkeypatch.setattr(caps, "HTTP_TRANSPORT", httpx.MockTransport(handler))

    flash_live = caps.media_capability("deepseek", "deepseek-flash")
    pro_live = caps.media_capability("deepseek", "deepseek-v4-pro")
    assert flash_live.inputs == frozenset({"image"})
    assert pro_live.inputs == frozenset()


def test_deepseek_context_window_from_models_endpoint(monkeypatch) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"data": [{"id": "deepseek-flash", "context_length": 2_000_000}]},
        )

    monkeypatch.setattr(app_config, "DEEPSEEK_API_KEY", "offline-deepseek-key")
    monkeypatch.setattr(context_windows, "_catalogues", {})
    monkeypatch.setattr(context_windows, "HTTP_TRANSPORT", httpx.MockTransport(handler))

    assert context_windows.provider_context_window("deepseek", "deepseek-flash") == 2_000_000
    assert context_windows.provider_context_window("deepseek", "deepseek-v4-pro") == 1_048_576


def test_deepseek_chat_503_when_key_missing(monkeypatch) -> None:
    monkeypatch.setattr(app_config, "DEEPSEEK_API_KEY", "")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    res = client.post(
        "/chat",
        json={"session_id": "ds-1", "user_id": "u", "message": "hi", "provider": "deepseek", "model": "deepseek-flash"},
    )
    assert res.status_code == 503
    assert "DEEPSEEK_API_KEY" in res.json()["detail"]
