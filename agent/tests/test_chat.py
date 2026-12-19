"""Tests for the Agent Panel API surface.

Covers the model picker contract (/models catalogue proxy, per-model effort
validation) and the /chat agent turn endpoint's key-guard behavior.
"""

import json
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft7Validator

from agent.api.core import config as app_config
from agent.api.core import panel_agent
from agent.api.main import app
from agent.api.endpoints import chat as chat_endpoint
from strands.experimental.agent_config import AGENT_CONFIG_SCHEMA

client = TestClient(app)
CONFIG_DIR = Path(__file__).resolve().parents[1] / "api" / "configs"


def _clear_provider_keys(monkeypatch):
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "")
    monkeypatch.setattr(app_config, "DEEPSEEK_API_KEY", "")
    monkeypatch.setattr(app_config, "XAI_API_KEY", "")
    monkeypatch.setattr(app_config, "GEMINI_API_KEY", "")
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.setattr(app_config, name, "", raising=False)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200


def test_chat_route_exists(monkeypatch):
    """POST /chat is the agent turn endpoint (SSE stream).

    The prior expectation (route absent) encoded the deleted-agent state; the
    replacement agent was built on explicit instruction. Without a key the
    route must refuse with 503 rather than 404/405.
    """
    _clear_provider_keys(monkeypatch)
    res = client.post(
        "/chat", json={"session_id": "s", "user_id": "u", "message": "hi"}
    )
    assert res.status_code == 503


def test_chat_503_when_selected_provider_missing_key(monkeypatch):
    _clear_provider_keys(monkeypatch)
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")
    res = client.post(
        "/chat",
        json={
            "session_id": "s",
            "user_id": "u",
            "message": "hi",
            "provider": "mistral",
            "model": "mistral-large-latest",
        },
    )
    assert res.status_code == 503
    assert "MISTRAL_API_KEY" in res.json()["detail"]


def test_chat_400_for_unknown_provider(monkeypatch):
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")
    res = client.post(
        "/chat",
        json={"session_id": "s", "user_id": "u", "message": "hi", "provider": "bedrock"},
    )
    assert res.status_code == 400


def test_models_endpoint_isolates_one_provider_failure(monkeypatch):
    """One provider's catalogue outage still lists the other configured providers."""
    _clear_provider_keys(monkeypatch)
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "mistral-test")
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")

    def catalogue(provider):
        if provider == "mistral":
            raise RuntimeError("catalogue offline")
        return [{"id": "grok-4.3", "owned_by": "xai", "provider": provider}]

    monkeypatch.setattr(chat_endpoint, "list_provider_models", catalogue)

    res = client.get("/models")

    assert res.status_code == 200
    body = res.json()
    assert body["data"] == [{"id": "grok-4.3", "owned_by": "xai", "provider": "xai"}]
    assert set(body["errors"]) == {"mistral"}
    assert "catalogue offline" in body["errors"]["mistral"]


def test_models_endpoint_lists_providers_at_the_same_time(monkeypatch):
    _clear_provider_keys(monkeypatch)
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "mistral-test")
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")
    # Each listing waits for the other to start: one after another, neither would ever pass.
    both_started = threading.Barrier(2, timeout=10)

    def catalogue(provider):
        both_started.wait()
        return [{"id": f"{provider}-model", "owned_by": provider, "provider": provider}]

    monkeypatch.setattr(chat_endpoint, "list_provider_models", catalogue)

    res = client.get("/models")

    assert res.status_code == 200
    assert [item["provider"] for item in res.json()["data"]] == panel_agent.configured_providers()


def test_models_endpoint_502_when_every_provider_fails(monkeypatch):
    _clear_provider_keys(monkeypatch)
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "mistral-test")

    def failing(provider):
        raise RuntimeError("catalogue offline")

    monkeypatch.setattr(chat_endpoint, "list_provider_models", failing)

    res = client.get("/models")

    assert res.status_code == 502
    assert "mistral" in res.json()["detail"]


def test_models_endpoint_503_without_key(monkeypatch):
    _clear_provider_keys(monkeypatch)

    res = client.get("/models")

    assert res.status_code == 503
    assert "provider" in res.json()["detail"]


def test_chat_providers_allowlist_limits_picker_catalogue_and_chat(monkeypatch):
    """RON_CHAT_PROVIDERS offers only the listed providers; other keys stay set (Live keeps GEMINI_API_KEY)."""
    _clear_provider_keys(monkeypatch)
    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nim-test")
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "mistral-test")
    monkeypatch.setattr(app_config, "GEMINI_API_KEY", "gemini-test")
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")
    monkeypatch.setenv("RON_CHAT_PROVIDERS", " mistral , NIM ")
    listed: list[str] = []

    def catalogue(provider):
        listed.append(provider)
        return [{"id": f"{provider}-model", "owned_by": provider, "provider": provider}]

    monkeypatch.setattr(chat_endpoint, "list_provider_models", catalogue)

    assert panel_agent.chat_providers() == ("nim", "mistral")
    assert panel_agent.configured_providers() == ["nim", "mistral"]
    assert client.get("/config").json()["providers"] == {"nim": True, "mistral": True}
    body = client.get("/models").json()
    assert sorted(listed) == ["mistral", "nim"]
    assert [item["provider"] for item in body["data"]] == ["nim", "mistral"]
    assert (body["default_provider"], body["default_model"]) == ("mistral", app_config.MISTRAL_DEFAULT_MODEL)
    for provider, model in (("gemini", "gemini-flash-lite-latest"), ("", "gemini-flash-lite-latest"), ("xai", "grok-4.3")):
        res = client.post("/chat", json={"session_id": "s", "user_id": "u", "message": "hi", "provider": provider, "model": model})
        assert res.status_code == 400
        assert "RON_CHAT_PROVIDERS=nim,mistral" in res.json()["detail"]
    assert client.get("/models/grok-4.3/efforts?provider=xai").status_code == 400

    monkeypatch.setenv("RON_CHAT_PROVIDERS", "nim,nvidia")
    with pytest.raises(ValueError, match="got nvidia"):
        panel_agent.chat_providers()


def test_efforts_endpoint_503_without_key(monkeypatch):
    _clear_provider_keys(monkeypatch)

    res = client.get("/models/grok-4.3/efforts?provider=xai")

    assert res.status_code == 503


@pytest.mark.parametrize("model,expected", [
    # https://docs.x.ai/docs/guides/reasoning summary table + strands_xai 0.6.1 docstring.
    ("grok-4.7", ["low", "medium", "high", "xhigh"]),
    ("grok-4.6", ["low", "medium", "high", "xhigh"]),
    ("grok-4.6-0801", ["low", "medium", "high", "xhigh"]),
    ("grok-4.5", ["low", "medium", "high"]),
    ("grok-4.3", ["none", "low", "medium", "high"]),
    ("grok-4.20-multi-agent", []),  # effort means agent count; not a depth control
    ("grok-4.20-0309-fast", []),
    ("grok-build-0.1", []),
    ("grok-3-mini", []),
])
def test_xai_efforts_are_documented_not_probed(monkeypatch, model, expected):
    _clear_provider_keys(monkeypatch)
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")

    res = client.get(f"/models/{model}/efforts?provider=xai")
    assert res.status_code == 200
    assert res.json()["efforts"] == expected


@pytest.mark.parametrize("model", [
    "mistral-small-latest",
    "mistral-medium-latest",
    "mistral-large-4-0",
    "mistral-large-latest",
    "mistral-5-flash",
    "mistral-5-nano",
    "zai-glm-5-3",
])
def test_mistral_efforts_match_native_sdk(monkeypatch, model):
    _clear_provider_keys(monkeypatch)
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "mistral-test")

    res = client.get(f"/models/{model}/efforts?provider=mistral")
    assert res.status_code == 200
    assert res.json()["efforts"] == []


@pytest.mark.parametrize("model,expected", [
    # https://ai.google.dev/gemini-api/docs/thinking "Controlling thinking" table +
    # image-generation guide, confirmed live on generateContent 2026-10-09.
    ("gemini-4-hydrogen", ["low", "medium", "high"]),
    ("models/gemini-4-hydrogen", ["low", "medium", "high"]),
    ("gemini-3.8-flash", ["low", "medium", "high"]),
    ("gemini-3.7-flash", ["low", "medium", "high"]),
    ("gemini-3.6-flash", ["minimal", "low", "medium", "high"]),
    ("gemini-3.5-flash", ["minimal", "low", "medium", "high"]),
    ("gemini-3.5-flash-lite", ["minimal", "low", "medium", "high"]),
    ("gemini-3.1-pro-preview", ["low", "medium", "high"]),
    ("gemini-3.1-pro-preview-customtools", ["low", "medium", "high"]),
    ("gemini-3.1-flash-lite", ["minimal", "low", "medium", "high"]),
    ("gemini-3.1-flash-lite-preview", ["minimal", "low", "medium", "high"]),
    ("gemini-3-flash-preview", ["minimal", "low", "medium", "high"]),
    ("gemini-3-pro-preview", ["low", "high"]),
    ("gemini-3.1-flash-image", ["minimal", "high"]),
    ("gemini-3.1-flash-lite-image", ["minimal", "high"]),
    ("gemini-nano-banana-2.1", ["minimal", "medium", "high"]),
    ("gemini-2.5-pro", ["low", "medium", "high"]),
    ("gemini-2.5-flash", ["low", "medium", "high"]),
    ("gemini-2.5-flash-lite", ["low", "medium", "high"]),
    ("gemini-flash-latest", ["low", "medium", "high"]),
    ("gemini-flash-lite-latest", ["minimal", "low", "medium", "high"]),
    ("gemini-pro-latest", ["low", "medium", "high"]),
    ("gemini-robotics-er-2-preview", ["minimal", "low", "medium", "high"]),
    ("models/gemini-3.8-flash", ["low", "medium", "high"]),
    ("gemini-3.8-flash-tts", []),  # "Thinking level is not supported for this model"
    ("gemini-3.5-transcribe", []),
    ("gemini-2.5-flash-image", []),
    ("gemini-3-pro-image", []),
    ("gemini-omni-1.1-flash", []),
    ("gemini-2.5-computer-use-preview-10-2025", []),
])
def test_gemini_efforts_are_documented_not_probed(monkeypatch, model, expected):
    _clear_provider_keys(monkeypatch)
    monkeypatch.setattr(app_config, "GEMINI_API_KEY", "gemini-test")

    res = client.get(f"/models/{model}/efforts?provider=gemini")
    assert res.status_code == 200
    assert res.json()["efforts"] == expected


def test_mistral_and_gemini_build_model_validate_effort(monkeypatch):
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "mistral-test")
    monkeypatch.setattr(app_config, "GEMINI_API_KEY", "gemini-test")
    from strands.models.openai_responses import OpenAIResponsesModel

    with pytest.raises(ValueError, match="Mistral reasoning_effort is not configured|does not accept reasoning_effort"):
        panel_agent.build_model("mistral", "mistral-large-latest", "high")
    model = panel_agent.build_model("mistral", "zai-glm-5-3")
    assert type(model) is OpenAIResponsesModel
    assert type(panel_agent.build_model("mistral", "mistral-small-latest")) is OpenAIResponsesModel

    with pytest.raises(ValueError, match="supported: low, medium, high"):
        panel_agent.build_model("gemini", "gemini-3.8-flash", "minimal", hosted_tools=False)
    with pytest.raises(ValueError, match="no thinking control"):
        panel_agent.build_model("gemini", "gemini-3.8-flash-tts", "high", hosted_tools=False)
    gemini = panel_agent.build_model("gemini", "gemini-3.5-flash", "minimal", hosted_tools=False)
    thinking = gemini.config["params"]["thinking_config"]
    assert thinking.include_thoughts is True
    assert thinking.thinking_level == "MINIMAL"
    assert panel_agent.build_model("gemini", "gemini-3.5-flash", hosted_tools=False).config["params"][
        "thinking_config"
    ].thinking_level is None


def test_xai_build_model_rejects_unsupported_effort(monkeypatch):
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")
    monkeypatch.setattr(panel_agent, "XAI_NATIVE_TOOLS_ENABLED", False)
    with pytest.raises(ValueError, match="xhigh"):
        panel_agent.build_model("xai", "grok-4.5", "xhigh")
    with pytest.raises(ValueError, match="rejects the parameter"):
        panel_agent.build_model("xai", "grok-build-0.1", "high")
    model = panel_agent.build_model("xai", "grok-4.6", "xhigh")
    assert model.config["reasoning_effort"] == "xhigh"


def test_agent_config_files_match_sdk_schema():
    validator = Draft7Validator(AGENT_CONFIG_SCHEMA)
    names = {f"{provider}.json" for provider in panel_agent.PROVIDERS}
    files = {path.name for path in CONFIG_DIR.glob("*.json")}
    assert files == names
    for name in names:
        payload = json.loads((CONFIG_DIR / name).read_text())
        validator.validate(payload)
        assert "model" not in payload
        # Constructor overrides own the actual async catalog. Config files
        # contain only the experimental loader's supported JSON structure.
        assert all(isinstance(value, str) for value in payload.get("tools", []))


def test_infer_provider_distinguishes_catalogue_from_native():
    assert panel_agent.infer_provider("grok-4.3") == "xai"
    assert panel_agent.infer_provider("gemini-2.5-flash") == "gemini"
    assert panel_agent.infer_provider("mistral-large-latest") == "mistral"
    assert panel_agent.infer_provider("gpt-5") == "openai"
    assert panel_agent.infer_provider("claude-sonnet-4-5") == "anthropic"


@pytest.mark.parametrize("provider,model", [("openai", "gpt-5"), ("anthropic", "claude-sonnet-4-5")])
def test_native_provider_key_guard_and_empty_efforts(monkeypatch, provider, model):
    _clear_provider_keys(monkeypatch)
    res = client.post("/chat", json={"session_id": "native", "message": "hi", "provider": provider, "model": model})
    assert res.status_code == 503
    assert f"{provider.upper()}_API_KEY" in res.json()["detail"]

    monkeypatch.setenv(f"{provider.upper()}_API_KEY", "offline-test")
    for suffix in (f"?provider={provider}", ""):
        res = client.get(f"/models/{model}/efforts{suffix}")
        assert res.status_code == 200
        assert res.json() == {"model": model, "provider": provider, "efforts": []}


def test_config_endpoint_reports_only_panel_providers(monkeypatch):
    _clear_provider_keys(monkeypatch)
    monkeypatch.setattr(app_config, "XAI_API_KEY", "xai-test")
    res = client.get("/config")
    assert res.status_code == 200
    body = res.json()
    assert body["features"]["chat"] is True
    assert body["providers"] == {
        "nim": False,
        "mistral": False,
        "deepseek": False,
        "xai": True,
        "gemini": False,
        "openai": False,
        "anthropic": False,
        "telnyx": False,
    }
    assert body["features"]["event_replay"] is True
    assert body["features"]["a2a"] is False
    assert body["runtime"]["session_settings_immutable"] is True


def test_run_binds_api_host_and_port(monkeypatch):
    """main.run() must bind uvicorn to API_HOST/API_PORT from config (systemd sets 127.0.0.1:8765)."""
    import importlib

    import uvicorn

    import agent.api.main as main_module

    calls = []
    monkeypatch.setattr(uvicorn, "run", lambda app, **kwargs: calls.append((app, kwargs)))
    monkeypatch.setenv("API_HOST", "127.0.0.1")
    monkeypatch.setenv("API_PORT", "18765")
    try:
        importlib.reload(app_config)
        main_module.run()
    finally:
        monkeypatch.undo()
        importlib.reload(app_config)

    assert calls == [(main_module.app, {"host": "127.0.0.1", "port": 18765})]
