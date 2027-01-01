"""Live tools: native SDK tools plus the Electron MCP client, minus tools BidiAgent cannot register."""

from strands.tools.decorator import DecoratedFunctionTool
from strands.tools.mcp import MCPClient
from strands.tools.tools import PythonAgentTool

from agent.api.core.live_io import context_text
from agent.api.core.live_tools import build_live_tools
from agent.api.core.panel_browser import browser_client_factory


def test_context_frame_is_not_a_model_turn():
    assert context_text({}) == ""
    text = context_text({"page_url": "https://example.com", "page_title": "Example"})
    assert "untrusted" in text
    assert "https://example.com" in text


def test_live_tools_are_native_and_exclude_tools_bidi_cannot_run():
    tools = build_live_tools("live-test-user", "panel")
    names = {value.tool_name for value in tools}
    for name in (
        "read", "write", "edit", "shell", "http_request", "graph", "swarm",
        "list_learned_skills", "subagent", "use_skill", "search_memory", "add_memory", "journal",
    ):
        assert name in names, name
    # think is text-only; ask_user interrupts (unsupported in bidi); tool_catalog
    # registers tools after the connection has declared its tools.
    for name in ("think", "ask_user", "tool_catalog", "mcp_client"):
        assert name not in names, name
    # The Brave tools are off unless RON_BRAVE_TOOLS=1.
    assert not {name for name in names if name.startswith("brave_")}
    host = [value for value in tools if value.tool_name in
            ("read", "write", "edit", "shell", "http_request")]
    assert all(isinstance(value, (DecoratedFunctionTool, PythonAgentTool)) for value in host)


def test_live_music_tools_and_lyria_skill_join_only_with_a_renderer_socket():
    """Every Live Music API message is a native async tool; the prompt guide is an Agent Skill (`skills`)."""
    from agent.api.core.live_tools import live_music_tools

    assert live_music_tools(None) == ([], "", None), "no socket to carry audio -> no music tools"

    async def emit(_frame):
        return None

    tools, addendum, music = live_music_tools(emit, "user-1")
    names = {value.tool_name for value in tools}
    assert names == {
        "music_set_weighted_prompts", "music_set_generation_config", "music_playback_control", "music_status",
        "music_take_status", "music_save", "music_discard_take", "music_close", "music_library", "music_playlists",
        "music_playlist_create", "music_playlist_add", "music_playlist_remove", "music_playlist_reorder", "music_playlist_delete", "skills",
    }
    assert all(isinstance(value, DecoratedFunctionTool) for value in tools)
    assert music.user_id == "user-1"
    assert "## Live music (Lyria RealTime)" in addendum and "<name>lyria-realtime-prompting</name>" in addendum


def test_live_browser_client_keeps_every_tool():
    client = browser_client_factory("user")()
    assert isinstance(client, MCPClient)
    assert client._prefix == "user_browser"
    assert not client._tool_filters
    assert client._background_thread is None


def test_live_searches_with_the_research_agent(monkeypatch):
    """Live carries ``research_agent``, whose spec Gemini Live accepts, and no router without a computer to reach."""
    from strands.bidi.models.google import GoogleGeminiLiveModel

    from agent.api.core import config

    monkeypatch.setenv("RON_BRAVE_TOOLS", "1")
    monkeypatch.setattr(config, "MISTRAL_API_KEY", "mistral-key")
    tools = {value.tool_name: value for value in build_live_tools("live-test-user", "panel") if not isinstance(value, MCPClient)}
    assert "research_agent" in tools and "mcp_router" not in tools
    model = GoogleGeminiLiveModel(model_id="gemini-live-1", client_args={"api_key": "test"})
    assert model._format_tools_for_live_api([tools["research_agent"].tool_spec, tools["account_router"].tool_spec])


def test_the_live_agents_helpers_read_the_web_themselves(monkeypatch):
    """A helper starts no helpers, the research agent included, so it has the web's own servers as the text agent's have."""
    from unittest.mock import AsyncMock

    from strands.vended_tools import read

    from agent.api.core import live_tools, provider_clients, teaching, web_tools
    from agent.api.core.use_skill import library_skills
    from agent.tests.test_panel_composition import OfflineModel

    web = MCPClient(lambda: None)
    monkeypatch.setattr(web, "load_tools", AsyncMock(return_value=[read]))
    monkeypatch.setattr(web_tools, "hosted_web_clients", lambda *, wait=True: [web])
    monkeypatch.setattr(provider_clients, "mcp_client_connected", lambda client: client is web)
    monkeypatch.setattr(live_tools, "child_model", lambda name: OfflineModel())
    monkeypatch.setattr(teaching, "agent_skills", lambda *args: library_skills()[:1])
    tools = {value.tool_name: value for value in build_live_tools("live-test-user", "panel") if not isinstance(value, MCPClient)}
    for name, asked in (("subagent", {"task": "x"}), ("use_skill", {"task": "x", "agent_type": library_skills()[0].name})):
        helper = tools[name]._builder(tools[name]._resolve(asked))
        try:
            assert tools[name]._max_depth == 1
            assert helper.tool_registry._tool_providers == [web]
            assert "retrieve_context" in helper.tool_registry.registry
        finally:
            helper.cleanup()


def test_no_tool_server_holds_up_the_live_agent(monkeypatch):
    """A voice agent is built with the MCP servers that are connected; one that hangs is left out, not waited for."""
    import threading
    import time

    from strands.bidi.models.google import GoogleGeminiLiveModel

    from strands.vended_tools import read

    from agent.api.core import live_tools, provider_clients

    answer = threading.Event()

    class Server(MCPClient):
        """A pooled MCP server whose connection doesn't answer until the event is set."""

        async def load_tools(self, **kwargs):
            answer.wait()
            return [read]

    def client(wait: bool = False) -> MCPClient:
        return provider_clients.get_mcp_client(("test-hanging",), lambda: Server(lambda: None), wait=wait)

    monkeypatch.setattr(live_tools, "live_browser_client", lambda browser: client())
    monkeypatch.setattr(live_tools, "build_live_tools", lambda *args, **kwargs: [])
    model = GoogleGeminiLiveModel(model_id="gemini-live-1", client_args={"api_key": "test"})
    try:
        started = time.monotonic()
        agent, _ = live_tools.create_live_agent(model, "live-test-user", "panel", "cloud")
        assert time.monotonic() - started < 5
        assert agent.tool_registry._tool_providers == []
        answer.set()
        hanging = client(wait=True)
        agent, _ = live_tools.create_live_agent(model, "live-test-user", "panel", "cloud")
        assert agent.tool_registry._tool_providers == [hanging]
    finally:
        answer.set()
        provider_clients.evict_mcp_clients(lambda key: key == ("test-hanging",))
