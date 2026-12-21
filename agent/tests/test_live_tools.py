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
        "list_learned_skills", "use_skill", "search_memory", "add_memory", "journal",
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


def test_brave_reaches_live_directly_and_mcp_router_stays_single(monkeypatch):
    """Brave tools join Live directly via ``web_tools()`` (not ``mcp_router``); routed servers share one ``mcp_router``."""
    from strands.bidi.models.google import GoogleGeminiLiveModel

    from agent.api.core import config
    from agent.api.core.web_tools import BRAVE_ANSWERS_TOOL_NAMES, BRAVE_SEARCH_TOOL_NAMES

    monkeypatch.setenv("RON_BRAVE_TOOLS", "1")
    monkeypatch.setattr(config, "BRAVE_SEARCH_API_KEY", "search-key")
    monkeypatch.setattr(config, "BRAVE_ANSWERS_API_KEY", "answers-key")
    tools = build_live_tools(
        "live-test-user",
        "panel",
        extra_routed_servers={"extra_mcp": {"url": "https://example.invalid/mcp"}},
    )
    by_name = {value.tool_name: value for value in tools}
    expected_brave = set(BRAVE_SEARCH_TOOL_NAMES) | set(BRAVE_ANSWERS_TOOL_NAMES)
    assert expected_brave <= by_name.keys()
    routers = [value for value in tools if value.tool_name == "mcp_router"]
    assert len(routers) == 1
    assert "brave" not in routers[0].tool_spec["description"].lower()
    model = GoogleGeminiLiveModel(model_id="gemini-live-1", client_args={"api_key": "test"})
    assert model._format_tools_for_live_api([by_name[name].tool_spec for name in sorted(expected_brave)])
    assert model._format_tools_for_live_api([routers[0].tool_spec])
