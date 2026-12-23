import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Load .env once up front so autouse isolation fixtures below always override developer env vars.
import agent.api.core.config  # noqa: E402, F401


@pytest.fixture(autouse=True)
def _isolated_build_root(monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory) -> None:
    """Build Agent workspaces (core/build_workspace.py) never land in the developer's ~/.ron/build."""
    from agent.api.core import config as app_config

    monkeypatch.setattr(app_config, "RON_BUILD_ROOT", tmp_path_factory.getbasetemp() / "ron-build")


@pytest.fixture(autouse=True)
def _offline_context_window_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    """Provider model metadata is network I/O; tests that need it install their own transport."""
    import httpx

    from agent.api.core import context_windows

    monkeypatch.setattr(context_windows, "HTTP_TRANSPORT",
                        httpx.MockTransport(lambda request: httpx.Response(503, request=request)))
    monkeypatch.setattr(context_windows, "_catalogues", {})


@pytest.fixture(autouse=True)
def _no_nim_key_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """NIM defaults in ``PROVIDERS``; a developer's real key or ``NIM_MODEL`` must not change test defaults."""
    from agent.api.core import config as app_config
    from agent.api.core import panel_agent

    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", None)
    monkeypatch.setattr(app_config, "NIM_DEFAULT_MODEL", "z-ai/glm-5.3-flash")
    monkeypatch.setattr(panel_agent, "NIM_DEFAULT_MODEL", "z-ai/glm-5.3-flash")


@pytest.fixture(autouse=True)
def _no_telnyx_key_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """A developer's real Telnyx key must not make tests list Telnyx's catalogue over the network."""
    from agent.api.core import config as app_config
    from agent.api.core import panel_agent

    monkeypatch.setattr(app_config, "TELNYX_API_KEY", None)
    monkeypatch.setattr(panel_agent, "_TELNYX_CARDS", {})


@pytest.fixture(autouse=True)
def _no_deepseek_key_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """A developer's real DeepSeek key must not make tests list DeepSeek's catalogue over the network."""
    from agent.api.core import config as app_config
    from agent.api.core import panel_agent

    monkeypatch.setattr(app_config, "DEEPSEEK_API_KEY", None)
    monkeypatch.setattr(panel_agent, "_DEEPSEEK_CARDS", {})


@pytest.fixture(autouse=True)
def _every_chat_provider_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """A developer's RON_CHAT_PROVIDERS allowlist (loaded from .env) must not change which providers tests see."""
    monkeypatch.delenv("RON_CHAT_PROVIDERS", raising=False)


@pytest.fixture(autouse=True)
def _no_strands_tools_mcp_by_default(monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory) -> None:
    """Offline tests must not dial external MCP servers, live HF buckets, or user connections unless explicitly configured."""
    from agent.api.core import config as app_config
    from agent.api.core import panel_storage

    monkeypatch.setattr(app_config, "STRANDS_TOOLS_MCP_URL", "")
    monkeypatch.setattr(app_config, "STRANDS_TOOLS_MCP_TOKEN", "")
    monkeypatch.setattr(app_config, "TELNYX_MCP_AUTHORIZATION", "")
    monkeypatch.setattr(app_config, "APIFY_TOKEN", None)
    monkeypatch.setattr(app_config, "EXA_API_KEY", None)
    monkeypatch.setattr(app_config, "BRIGHTDATA_API_KEY", None)
    monkeypatch.setattr(app_config, "ASTA_MCP_URL", "")
    monkeypatch.setattr(app_config, "COMPUTER_MCP_URL", "")
    monkeypatch.setattr(app_config, "CONNECTIONS_DIR", tmp_path_factory.getbasetemp() / "ron-connections")
    monkeypatch.delenv("REN_HUB_URL", raising=False)
    monkeypatch.delenv("RON_BRAVE_TOOLS", raising=False)
    monkeypatch.setenv("PANEL_STORAGE", "memory")
    monkeypatch.setattr(panel_storage, "_storage", None)
    monkeypatch.setattr(app_config, "AGENT_SCHEDULES_ENABLED", False)
