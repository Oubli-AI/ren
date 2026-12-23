"""``core/web_tools.py``: native Exa ``web_search`` + hosted Exa/Bright Data/Apify/Firecrawl MCP clients."""

from __future__ import annotations

import asyncio
import time

import pytest

from agent.api.core import config as app_config
from agent.api.core import web_tools as web
from agent.api.core.live_tools import live_host_tools
from agent.api.core.panel_agent import PROJECT_TOOLS_DIR
from agent.api.core.panel_tools import DOCUMENT_TOOL_NAMES, build_core_tools

VENDED = (*web.EXA_TOOL_NAMES,)


@pytest.fixture
def keys(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    for name in ("EXA_API_KEY", "BRIGHTDATA_API_KEY", "APIFY_TOKEN", "ASTA_API_KEY"):
        monkeypatch.setattr(app_config, name, None)
    monkeypatch.setattr(app_config, "APIFY_MCP_URL", "")
    monkeypatch.setattr(app_config, "QUICKWIT_URL", "")
    monkeypatch.setattr(app_config, "FIRECRAWL_MCP", False)
    monkeypatch.setattr(app_config, "DEEPGRAM_API_KEY", "")
    return monkeypatch


def test_no_keys_no_web_tools(keys: pytest.MonkeyPatch) -> None:
    assert web.web_tools() == []
    assert not {t.tool_name for t in build_core_tools(PROJECT_TOOLS_DIR)} & set(VENDED)


def test_each_provider_joins_with_its_key(keys: pytest.MonkeyPatch) -> None:
    web.close_pooled_web_clients()
    try:
        keys.setattr(app_config, "EXA_API_KEY", "set")
        assert tuple(t.tool_name for t in web.web_tools()) == web.EXA_TOOL_NAMES
        keys.setattr(app_config, "BRIGHTDATA_API_KEY", "set")
        prefixes = [client._prefix for client in web.hosted_web_clients(brave=False)]
        assert prefixes == [web.EXA_PREFIX, web.BRIGHT_DATA_PREFIX]
        keys.setattr(app_config, "QUICKWIT_URL", "http://quickwit:7280")
        assert web.QUICKWIT_PREFIX in [client._prefix for client in web.hosted_web_clients(brave=False)]
        keys.setattr(app_config, "ASTA_MCP_URL", "https://asta-tools.allen.ai/mcp/v1")
        assert web.hosted_web_mcp_servers()[web.SEMANTIC_SCHOLAR_PREFIX] == {
            "url": "https://asta-tools.allen.ai/mcp/v1", "headers": {}}, "it needs no key"
        keys.setattr(app_config, "ASTA_API_KEY", "set")
        assert web.hosted_web_mcp_servers()[web.SEMANTIC_SCHOLAR_PREFIX]["headers"] == {"x-api-key": "set"}
        keys.setattr(app_config, "APIFY_TOKEN", "set")
        assert tuple(t.tool_name for t in web.web_tools()) == (*web.EXA_TOOL_NAMES, "places_search")
    finally:
        web.close_pooled_web_clients()


def test_deepgrams_server_and_skills_reach_every_agent(keys: pytest.MonkeyPatch) -> None:
    from agent.api.core import provider_clients
    from agent.api.core.use_skill import library_skills

    assert web.deepgram_client(wait=False) is None
    opened: list[object] = []
    keys.setattr(provider_clients, "get_mcp_client", lambda key, factory, *, wait: opened.append(key) or factory())
    keys.setattr(app_config, "DEEPGRAM_API_KEY", "set")
    assert [client._prefix for client in web.hosted_web_clients(brave=False) if client._prefix == web.DEEPGRAM_PREFIX]
    assert ("deepgram", "set") in opened and web.is_web_tool("deepgram_search")
    names = {skill.name for skill in library_skills() if skill.path is not None and "deepgram" in skill.path.parts}
    assert len(names) == 13 and "text-to-speech" in names and "setup-mcp" not in names


def test_every_agent_tool_set_carries_them(keys: pytest.MonkeyPatch) -> None:
    for name in ("EXA_API_KEY", "BRIGHTDATA_API_KEY"):
        keys.setattr(app_config, name, "set")
    assert set(VENDED) <= {t.tool_name for t in build_core_tools(PROJECT_TOOLS_DIR)}
    assert set(VENDED) <= {t.tool_name for t in build_core_tools(PROJECT_TOOLS_DIR, names=DOCUMENT_TOOL_NAMES)}
    assert set(VENDED) <= {t.tool_name for t in live_host_tools(PROJECT_TOOLS_DIR)}
    assert set(web.hosted_web_mcp_servers()) == {"exa", "brightdata"}


def test_http_request_is_strands_vended_tool() -> None:
    from strands.vended_tools import http_request

    assert http_request in build_core_tools(PROJECT_TOOLS_DIR)
    assert http_request in live_host_tools(PROJECT_TOOLS_DIR)


def test_web_tool_names() -> None:
    assert web.is_web_tool("web_search") and web.is_web_tool("exa_search") and web.is_web_tool("brightdata_scrape")
    assert web.is_web_tool("places_search") and web.is_web_tool("apify_call-actor")
    assert web.is_web_tool("quickwit_search") and web.is_web_tool("semantic_scholar_snippet_search")
    assert web.is_web_tool("firecrawl_scrape") and not web.is_web_tool("brave_answers")
    assert not web.is_web_tool("tavily_search") and not web.is_web_tool("olostep_answers")


@pytest.fixture
def apify_like_server():
    """A real Streamable HTTP MCP server named like Apify's: its generic Actor tools, a management tool and an Actor's tool."""
    import socket
    import threading
    import time

    import uvicorn
    from fastmcp import FastMCP

    server = FastMCP("apify-like")
    seen: dict[str, str] = {}
    def echo(query: str = "") -> str:
        return query

    for name in (*web.APIFY_CORE_TOOLS, "create-schedule", "apify--website-content-crawler"):
        server.tool(echo, name=name)

    app = server.http_app(path="/")

    async def remember(scope, receive, send):
        if scope["type"] == "http":
            seen["authorization"] = dict(scope["headers"]).get(b"authorization", b"").decode()
        await app(scope, receive, send)

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    uv = uvicorn.Server(uvicorn.Config(remember, host="127.0.0.1", port=port, log_level="warning", lifespan="on"))
    thread = threading.Thread(target=uv.run, daemon=True)
    thread.start()
    while not uv.started:
        time.sleep(0.02)
    try:
        yield f"http://127.0.0.1:{port}/", seen
    finally:
        uv.should_exit = True
        thread.join(5)


def test_apify_lists_only_its_actor_workflow_on_every_agent(keys: pytest.MonkeyPatch, apify_like_server) -> None:
    url, seen = apify_like_server
    keys.setattr(app_config, "APIFY_TOKEN", "apify-token")
    keys.setattr(app_config, "APIFY_MCP_URL", url)
    [client] = web.hosted_web_clients()
    try:
        names = [t.tool_name for t in asyncio.run(client.load_tools())]
    finally:
        client.stop(None, None, None)
    assert [t.tool_name for t in web.web_tools()] == ["places_search"]
    assert names == [f"apify_{name}" for name in web.APIFY_CORE_TOOLS]
    assert seen["authorization"] == "Bearer apify-token"


def test_apify_catalog_server_stages_the_rest(keys: pytest.MonkeyPatch, apify_like_server) -> None:
    url, _ = apify_like_server
    assert web.apify_server_config() == {}
    keys.setattr(app_config, "APIFY_TOKEN", "apify-token")
    keys.setattr(app_config, "APIFY_MCP_URL", url)
    assert web.apify_server_config() == {
        "apify": {"url": url, "headers": {"Authorization": "Bearer apify-token"}}}
    client = web.apify_client_factory()()
    with client:
        names = sorted(t.tool_name for t in client.list_tools_sync())
    assert names == ["apify_apify--website-content-crawler", "apify_create-schedule"]
    assert 'tool_catalog(action="load", name="apify")' in web.APIFY_PROMPT


def test_compression_starts_at_the_token_budget_on_large_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    from strands.models.openai import OpenAIModel
    from strands.models.routing import ModelRouter, RoutingCandidate

    from agent.api.core import panel_agent

    def model(window: int | None) -> OpenAIModel:
        built = OpenAIModel(client_args={"api_key": "unused"}, model_id="m")
        if window is not None:
            built.update_config(context_window_limit=window)
        return built

    monkeypatch.setattr(panel_agent, "PANEL_CONTEXT_COMPRESSION_THRESHOLD", 0.87)
    monkeypatch.setattr(panel_agent, "PANEL_CONTEXT_BUDGET_TOKENS", 128_000)
    assert panel_agent.compression_threshold(model(1_048_576)) == 128_000 / 1_048_576
    assert panel_agent.compression_threshold(model(128_000)) == 0.87
    assert panel_agent.compression_threshold(model(None)) == 0.87
    router = ModelRouter([RoutingCandidate(model(1_048_576)), RoutingCandidate(model(1_048_576))])
    assert panel_agent.compression_threshold(router) == 128_000 / 1_048_576
    monkeypatch.setattr(panel_agent, "PANEL_CONTEXT_BUDGET_TOKENS", 0)
    assert panel_agent.compression_threshold(model(1_048_576)) == 0.87


def test_hosted_web_clients_are_pooled_and_released_on_shutdown(keys: pytest.MonkeyPatch) -> None:
    from concurrent import futures

    from agent.api.core import provider_clients

    keys.setattr(app_config, "APIFY_TOKEN", "apify-pool-token")
    keys.setattr(app_config, "APIFY_MCP_URL", "https://mcp.apify.invalid")
    web.close_pooled_web_clients()
    try:
        [first] = web.hosted_web_clients()
        [second] = web.hosted_web_clients()
        assert first is second
        assert provider_clients.is_lifespan_mcp_client(first)
        assert provider_clients.LIFESPAN_MCP_CONSUMER in first._consumers
        # Removing an individual agent's consumer must not tear down the pooled client.
        first.add_consumer("agent-1")
        first.remove_consumer("agent-1")
        assert provider_clients.LIFESPAN_MCP_CONSUMER in first._consumers
        # After a failed connection another client connects in the background, and takes over once it has its tools.
        first._connection_failed = True
        assert web.hosted_web_clients() == [first]
        replacement = provider_clients._mcp_replacements[next(iter(provider_clients._mcp_replacements))]
        futures.wait([provider_clients._mcp_loads[replacement]])
        replacement._connection_failed = False
        loaded: futures.Future[list[str]] = futures.Future()
        loaded.set_result(["tool"])
        provider_clients._mcp_loads[replacement] = loaded
        [recovered] = web.hosted_web_clients()
        assert recovered is replacement
        while provider_clients.LIFESPAN_MCP_CONSUMER in first._consumers:
            time.sleep(0.01)
        assert provider_clients.LIFESPAN_MCP_CONSUMER in recovered._consumers
    finally:
        web.close_pooled_web_clients()
    assert not provider_clients.is_lifespan_mcp_client(recovered)
