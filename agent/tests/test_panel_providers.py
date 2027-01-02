"""Native provider configuration contracts; all clients mocked, no network."""

import builtins
import json
import socket
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from jsonschema import Draft7Validator
from strands.experimental.agent_config import AGENT_CONFIG_SCHEMA

from agent.api.core import config as app_config
from agent.api.core import panel_agent


@pytest.fixture(autouse=True)
def isolated_providers(monkeypatch):
    def no_network(*args, **kwargs):
        raise AssertionError("Provider tests must not access the network")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    for provider in panel_agent.PROVIDERS:
        prefix = provider.upper()
        monkeypatch.delenv(f"{prefix}_API_KEY", raising=False)
        monkeypatch.setattr(app_config, f"{prefix}_API_KEY", None, raising=False)
    for prefix in ("OPENAI", "ANTHROPIC"):
        for suffix in ("MODEL", "MAX_RETRIES", "HOSTED_TOOLS", "MAX_TOKENS", "VECTOR_STORE_IDS"):
            monkeypatch.delenv(f"{prefix}_{suffix}", raising=False)
        monkeypatch.setattr(app_config, f"{prefix}_DEFAULT_MODEL", None, raising=False)


@pytest.mark.parametrize("provider", ["openai", "anthropic"])
def test_key_lookup_and_selection(monkeypatch, provider):
    key_name = f"{provider.upper()}_API_KEY"
    assert panel_agent.provider_api_key(provider) is None
    monkeypatch.setattr(app_config, key_name, "config-test-key", raising=False)
    assert panel_agent.provider_api_key(provider) == "config-test-key"
    monkeypatch.setenv(key_name, "environment-test-key")
    assert panel_agent.provider_api_key(provider) == "environment-test-key"
    assert panel_agent.configured_providers() == [provider]
    monkeypatch.setenv(f"{provider.upper()}_MODEL", "custom-model")
    assert panel_agent.default_selection() == (provider, "custom-model")


@pytest.mark.parametrize("provider,default", [
    ("openai", "gpt-4o"), ("anthropic", "claude-sonnet-4-5"),
])
def test_native_defaults(monkeypatch, provider, default):
    assert panel_agent.provider_default_model(provider) == default
    monkeypatch.setattr(app_config, f"{provider.upper()}_DEFAULT_MODEL", "config-model")
    assert panel_agent.provider_default_model(provider) == "config-model"


@pytest.mark.parametrize("model_id,provider", [
    ("gpt-4o", "openai"), ("gpt-5.2", "openai"), ("o3", "openai"),
    ("claude-sonnet-4-5", "anthropic"),
    ("grok-4.3", "xai"),
    ("moonshotai/Kimi-K3.1-Pro", "telnyx"), ("zai-org/GLM-5.3-Flash", "telnyx"),
    ("z-ai/glm-5.3-flash", "nim"),
    ("gemini-2.5-flash", "gemini"), ("mistral-large-latest", "mistral"),
])
def test_inference_preserves_catalogue_routing(model_id, provider):
    assert panel_agent.infer_provider(model_id) == provider


@pytest.mark.parametrize("provider", ["openai", "anthropic"])
def test_missing_key_does_not_import_native_sdk(monkeypatch, provider):
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name in ("strands.models.openai_responses", "strands.models.anthropic", "openai", "anthropic"):
            raise AssertionError("Missing-key paths must not import optional native providers")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    with pytest.raises(ValueError, match=f"{provider.upper()}_API_KEY"):
        panel_agent.build_model(provider, panel_agent.provider_default_model(provider))
    assert panel_agent.list_provider_models(provider) == []


def test_openai_builds_native_stateless_model_and_merges_tools(monkeypatch):
    from strands.models.model import CacheConfig
    from strands.models.openai_responses import OpenAIResponsesModel

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MAX_RETRIES", "0")
    monkeypatch.setenv("OPENAI_HOSTED_TOOLS", "web_search,file_search,code_interpreter,web_search")
    monkeypatch.setenv("OPENAI_VECTOR_STORE_IDS", "vs_test_a, vs_test_b")
    model = panel_agent.build_model("openai", "gpt-4o")
    assert type(model) is OpenAIResponsesModel
    assert model.stateful is False
    # Strands makes its own client per request from client_args (no shared client, SDK default timeout).
    assert model._custom_client is None
    assert model.client_args == {"api_key": "test-key", "max_retries": 0}
    assert model.config["cache_config"] == CacheConfig()
    expected = [
        {"type": "web_search"},
        {"type": "file_search", "vector_store_ids": ["vs_test_a", "vs_test_b"]},
        {"type": "code_interpreter", "container": {"type": "auto"}},
    ]
    assert model.config["params"]["tools"] == expected
    messages = [{"role": "user", "content": [{"text": "hello"}]}]
    local_tools = [{"name": "local", "description": "Local tool", "inputSchema": {"json": {"type": "object"}}}]
    request = model._format_request(messages, local_tools, None, model_state={"previous_response_id": "old"})
    assert request["tools"][:3] == expected
    assert request["tools"][3]["name"] == "local"
    assert "previous_response_id" not in request
    assert model.config["params"]["tools"] == expected
    assert len(model._format_request(messages, local_tools, None)["tools"]) == 4


def test_openai_reasoning_and_default_tools(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    model = panel_agent.build_model("openai", "gpt-5", "high")
    # Unset OPENAI_HOSTED_TOOLS -> documented default web_search on current models.
    assert model.config["params"] == {"reasoning": {"effort": "high"}, "tools": [{"type": "web_search"}]}
    assert model.client_args == {"api_key": "test-key"}  # the SDK's own retry default
    monkeypatch.setenv("OPENAI_HOSTED_TOOLS", "")  # explicit empty disables
    assert "tools" not in panel_agent.build_model("openai", "gpt-5").config.get("params", {})
    with pytest.raises(ValueError, match="requires a gpt-5"):
        panel_agent.build_model("openai", "gpt-4o", "high")
    with pytest.raises(ValueError, match="Invalid OpenAI"):
        panel_agent.build_model("openai", "gpt-5", "invented")


@pytest.mark.parametrize("tools,model_id,error", [
    ("image_generation", "gpt-4o", "supports only"),
    ("mcp", "gpt-4o", "supports only"),
    ("file_search", "gpt-4o", "OPENAI_VECTOR_STORE_IDS"),
])
def test_hosted_tools_reject_unsupported_configuration(monkeypatch, tools, model_id, error):
    monkeypatch.setenv("OPENAI_HOSTED_TOOLS", tools)
    with pytest.raises(ValueError, match=error):
        panel_agent.openai_hosted_tools(model_id)


def test_anthropic_required_fields_and_preserved_function_tools(monkeypatch):
    import anthropic
    from strands.models.anthropic import AnthropicModel
    from strands.models.model import CacheConfig

    client = Mock()
    monkeypatch.setattr(anthropic, "AsyncAnthropic", client)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("ANTHROPIC_MAX_TOKENS", "4096")
    monkeypatch.setenv("ANTHROPIC_MAX_RETRIES", "3")
    model = panel_agent.build_model("anthropic", "claude-sonnet-4-5")
    assert type(model) is AnthropicModel
    client.assert_called_once_with(api_key="test-key", max_retries=3)
    # Defaults per platform.claude.com web-search-tool / web-fetch-tool docs (basic versions).
    assert model.config == {
        "model_id": "claude-sonnet-4-5", "max_tokens": 4096,
        "cache_config": CacheConfig(strategy="auto", system_prompt_ttl=True, tools_ttl=True, messages_ttl=True),
        "anthropic_tools": [
            {"type": "web_search_20250305", "name": "web_search"},
            {"type": "web_fetch_20250910", "name": "web_fetch"},
        ],
    }
    request = model.format_request(
        [{"role": "user", "content": [{"text": "hello"}]}],
        [{"name": "local", "description": "Local tool", "inputSchema": {"json": {"type": "object"}}}],
    )
    assert request["max_tokens"] == 4096
    # Adapter appends server tools alongside function tools (anthropic.py L505-509).
    assert request["tools"][0]["name"] == "local"
    assert {t.get("type") for t in request["tools"]} >= {"web_search_20250305", "web_fetch_20250910"}


def test_anthropic_writes_its_full_output_by_default(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.delenv("ANTHROPIC_MAX_TOKENS", raising=False)
    assert panel_agent.build_model("anthropic", "claude-opus-5-5").config["max_tokens"] == 128000


def test_anthropic_rejects_unwired_effort_and_honours_hosted_override(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    with pytest.raises(ValueError, match="reasoning_effort is not configured"):
        panel_agent.build_model("anthropic", "claude-sonnet-4-5", "high")
    monkeypatch.setenv("ANTHROPIC_HOSTED_TOOLS", "web_fetch")
    assert [t["name"] for t in panel_agent.build_model("anthropic", "claude-sonnet-4-5").config["anthropic_tools"]] == ["web_fetch"]
    monkeypatch.setenv("ANTHROPIC_HOSTED_TOOLS", "")
    assert "anthropic_tools" not in panel_agent.build_model("anthropic", "claude-sonnet-4-5").config
    monkeypatch.setenv("ANTHROPIC_HOSTED_TOOLS", "code_execution")
    with pytest.raises(ValueError, match="supports only"):
        panel_agent.build_model("anthropic", "claude-sonnet-4-5")


@pytest.mark.parametrize("provider,setting,value", [
    ("openai", "OPENAI_MAX_RETRIES", "-1"),
    ("anthropic", "ANTHROPIC_MAX_RETRIES", "invalid"),
    ("anthropic", "ANTHROPIC_MAX_TOKENS", "0"),
])
def test_invalid_numeric_config_fails_locally(monkeypatch, provider, setting, value):
    monkeypatch.setenv(f"{provider.upper()}_API_KEY", "test-key")
    monkeypatch.setenv(setting, value)
    with pytest.raises(ValueError, match=setting):
        panel_agent.build_model(provider, panel_agent.provider_default_model(provider))


@pytest.mark.parametrize("provider,sdk_name,class_name,ids,expected", [
    ("openai", "openai", "OpenAI", ["gpt-4o", "gpt-5", "o3", "gpt-4o-audio-preview", "gpt-realtime",
                                   "gpt-4o-mini-search-preview", "text-embedding-3-small", "dall-e-3",
                                   "o1-mini", "o1-preview-2024-09-12"],
     ["gpt-4o", "gpt-5", "o3"]),
    ("anthropic", "anthropic", "Anthropic", ["claude-sonnet-4-5", "claude-opus-4-5"],
     ["claude-sonnet-4-5", "claude-opus-4-5"]),
])
def test_native_catalogue_uses_own_client_and_closes(monkeypatch, provider, sdk_name, class_name, ids, expected):
    import importlib
    from unittest.mock import MagicMock

    sdk = importlib.import_module(sdk_name)
    client = MagicMock()
    # Iterator contract exercises SDK page iteration, not just .data (first page).
    client.models.list.return_value = iter(SimpleNamespace(id=model_id) for model_id in ids)
    constructor = Mock(return_value=client)
    monkeypatch.setattr(sdk, class_name, constructor)
    monkeypatch.setenv(f"{provider.upper()}_API_KEY", "test-key")
    models = panel_agent.list_provider_models(provider)
    assert models == [{"id": model_id, "owned_by": provider, "provider": provider} for model_id in expected]
    constructor.assert_called_once_with(api_key="test-key")
    client.__exit__.assert_called_once()


def test_mistral_lists_the_models_that_can_chat(monkeypatch):
    from mistralai.client.models import BaseModelCard, ModelCapabilities, ModelList
    from mistralai.client.models_ import Models

    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "test-key")
    monkeypatch.setattr(Models, "list", lambda self: ModelList(data=[
        BaseModelCard(id="mistral-5-flash", capabilities=ModelCapabilities(completion_chat=True), owned_by="mistralai"),
        BaseModelCard(id="mistral-embed", capabilities=ModelCapabilities(embedding=True), owned_by="mistralai"),
    ]))
    assert panel_agent.list_provider_models("mistral") == [{"id": "mistral-5-flash", "owned_by": "mistralai", "provider": "mistral"}]


def test_native_catalogue_propagates_failure_and_closes(monkeypatch):
    import openai
    from unittest.mock import MagicMock

    client = MagicMock()
    client.models.list.side_effect = RuntimeError("catalogue unavailable")
    monkeypatch.setattr(openai, "OpenAI", Mock(return_value=client))
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    with pytest.raises(RuntimeError, match="catalogue unavailable"):
        panel_agent.list_provider_models("openai")
    client.__exit__.assert_called_once()


def test_gemini_xai_mistral_hosted_tools(monkeypatch):
    monkeypatch.setattr(app_config, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(app_config, "XAI_API_KEY", "test-key")
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "test-key")
    monkeypatch.setattr(panel_agent, "XAI_NATIVE_TOOLS_ENABLED", True)
    monkeypatch.delenv("GEMINI_HOSTED_TOOLS", raising=False)  # the default, whatever the local .env says
    gemini = panel_agent.build_model("gemini", "gemini-4-hydrogen")
    # Temporarily commented out due to Gemini free tier until bill can be paid:
    # assert [t.model_dump(exclude_none=True) for t in gemini.config["gemini_tools"]] == [
    #     {"google_search": {}}, {"url_context": {}}, {"code_execution": {}},
    # ]
    # assert gemini.config["params"]["tool_config"].include_server_side_tool_invocations is True
    assert panel_agent.gemini_hosted_tools() == []
    assert "gemini_tools" not in gemini.config
    assert "tool_config" not in gemini.config["params"]
    assert gemini.config["params"]["thinking_config"].include_thoughts is True
    # Gemma on the Gemini API rejects url_context (400 "Url Context as tool is not enabled for this model").
    gemma = panel_agent.build_model("gemini", "gemma-4-31b-it")
    # Temporarily commented out due to Gemini free tier until bill can be paid:
    # assert [t.model_dump(exclude_none=True) for t in gemma.config["gemini_tools"]] == [
    #     {"google_search": {}}, {"code_execution": {}},
    # ]
    # monkeypatch.setenv("GEMINI_HOSTED_TOOLS", "google_search")
    # assert len(panel_agent.build_model("gemini", "gemini-flash-latest").config["gemini_tools"]) == 1
    assert "gemini_tools" not in gemma.config
    monkeypatch.setenv("GEMINI_HOSTED_TOOLS", "google_search")
    assert panel_agent.gemini_hosted_tools() == []
    assert "gemini_tools" not in panel_agent.build_model("gemini", "gemini-4-hydrogen").config
    xai = panel_agent.build_model("xai", "grok-4.6")
    assert xai.config["include"] == ["inline_citations", "web_search_call_output", "x_search_call_output", "verbose_streaming"]
    # Every agent has the web_search tool (core/web_tools.py); xAI refuses two tools of one name, so Grok's own
    # web_search is only for the Grok searchers.
    assert len(xai.config["xai_tools"]) == 3
    assert not any(tool.HasField("web_search") for tool in xai.config["xai_tools"])
    assert xai.config["xai_tools"][0].x_search.enable_image_understanding is True
    assert xai.config["xai_tools"][0].x_search.enable_video_understanding is True
    assert xai.config["xai_tools"][2].HasField("image_generation")
    searcher = panel_agent.build_model("xai", "grok-4.6", hosted_web_search=True)
    assert len(searcher.config["xai_tools"]) == 4
    assert searcher.config["xai_tools"][0].web_search.enable_image_understanding is True
    assert searcher.config["xai_tools"][0].web_search.enable_image_search is True
    # Mistral: web_search/code_interpreter are Conversations/Agents API only, not chat completions.
    mistral = panel_agent.build_model("mistral", "mistral-large-latest")
    assert not any("tool" in key for key in mistral.config)
    assert panel_agent.NATIVE_PROVIDER_CAPABILITIES["mistral"]["hosted_tools_default"] == ()
    # Every model makes its own SDK client from client_args (Strands' default); none is shared.
    assert "async_client" not in mistral.client_args
    assert gemini._custom_client is None and gemini.client_args["api_key"]
    assert xai._custom_client is None and xai.client_args["api_key"]


def test_mistral_is_the_default_provider_and_nim_builds_the_sdk_openai_model(monkeypatch):
    from strands.models.openai import OpenAIModel

    from agent.api.core import config as app_config

    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-test")
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "mistral-test")
    assert panel_agent.default_selection() == ("mistral", app_config.MISTRAL_DEFAULT_MODEL)
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", None)
    assert panel_agent.default_selection() == ("nim", "z-ai/glm-5.3-flash")

    model = panel_agent.build_model("nim", "z-ai/glm-5.3-flash", "max")
    assert type(model) is OpenAIModel
    assert model._custom_client is None
    assert model.client_args == {"api_key": "nvapi-test", "base_url": "https://integrate.api.nvidia.com/v1"}
    config = model.get_config()
    assert config["model_id"] == "z-ai/glm-5.3-flash" and config["params"] == {"reasoning_effort": "max"}
    assert config["context_window_limit"] == 1_048_576
    assert "params" not in panel_agent.build_model("nim", "z-ai/glm-5.3-flash").get_config()
    with pytest.raises(ValueError, match="supported: low, high, max"):
        panel_agent.build_model("nim", "z-ai/glm-5.3-flash", "medium")


def test_gemini_4_hydrogen_is_gemini_default_text_model_and_live_stays_3_8_live(monkeypatch):
    from strands.models.gemini import GeminiModel
    from agent.api.core import config as app_config
    from agent.api.endpoints import bidi

    monkeypatch.setattr(app_config, "GEMINI_API_KEY", "gemini-free-tier-test")
    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-test")
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "mistral-test")
    assert panel_agent.provider_default_model("gemini") == "gemini-4-hydrogen"
    assert panel_agent.default_selection() == ("mistral", app_config.MISTRAL_DEFAULT_MODEL)
    assert bidi.DEFAULT_MODEL == "gemini-live-1"

    model = panel_agent.build_model("gemini", "gemini-4-hydrogen", "high")
    assert type(model) is GeminiModel
    assert model.config["model_id"] == "gemini-4-hydrogen"
    assert "gemini_tools" not in model.config
    assert model.config["params"]["thinking_config"].thinking_level == "HIGH"
    with pytest.raises(ValueError, match="supported: low, medium, high"):
        panel_agent.build_model("gemini", "gemini-4-hydrogen", "minimal")


def test_nim_catalogue_includes_requested_models_with_windows_vision_and_efforts(monkeypatch):
    from strands.models.openai import OpenAIModel

    from agent.api.core import context_windows, media_capabilities as caps

    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-offline-test")

    expected = {
        "moonshotai/kimi-k3.1-pro": (1_048_576, ("low", "high", "max")),
        "thinkingmachines/inkling-2-mini": (1_000_000, ("none", "minimal", "low", "medium", "high", "xhigh", "max")),
        "thinkingmachines/inkling-2-small": (1_000_000, ("none", "minimal", "low", "medium", "high", "xhigh", "max")),
        "stepfun-ai/step-5-preview": (1_000_000, ()),
        "nvidia/nemotron-3.5-super-vl-120b-a12b": (1_048_576, ("none", "low", "high")),
    }

    listed = panel_agent.list_provider_models("nim")
    ids = [entry["id"] for entry in listed]
    assert len(ids) == len(set(ids))
    by_id = {entry["id"]: entry for entry in listed}

    for model_id, (window, efforts) in expected.items():
        assert model_id in by_id
        assert by_id[model_id]["provider"] == "nim"
        assert by_id[model_id]["owned_by"] == model_id.split("/", 1)[0]
        assert panel_agent.infer_provider(model_id) == "nim"
        assert context_windows.provider_context_window("nim", model_id) == window
        assert panel_agent.NIM_REASONING_EFFORTS_BY_MODEL.get(model_id, ()) == efforts

        cap = caps.media_capability("nim", model_id)
        assert cap.known is True
        assert cap.image is True
        assert cap.tool_result_images is False
        assert model_id in cap.source

        model = panel_agent.build_model("nim", model_id, efforts[-1] if efforts else None)
        assert type(model) is OpenAIModel
        assert model.context_window_limit == window
        assert model.model_info.capabilities.accepted_mime_types == ()

        with pytest.raises(ValueError, match="does not accept reasoning_effort"):
            panel_agent.build_model("nim", model_id, "unsupported-effort")

    # Telnyx mixed-case Kimi K3.1 Pro still infers Telnyx when provider is omitted.
    assert panel_agent.infer_provider("moonshotai/Kimi-K3.1-Pro") == "telnyx"
