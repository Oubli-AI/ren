"""``core/web_tools.py``: Tavily, Exa and Bright Data as strands_tools vends them, and Olostep, each where its key is set."""

from __future__ import annotations

import pytest

from agent.api.core import config as app_config
from agent.api.core import web_tools as web
from agent.api.core.deep_research import research_mcp_servers
from agent.api.core.live_tools import live_host_tools
from agent.api.core.panel_agent import PROJECT_TOOLS_DIR
from agent.api.core.panel_tools import DOCUMENT_TOOL_NAMES, build_core_tools

VENDED = (*web.TAVILY_TOOL_NAMES, *web.EXA_TOOL_NAMES, *web.BRIGHT_DATA_TOOL_NAMES)


@pytest.fixture
def keys(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    for name in ("TAVILY_API_KEY", "EXA_API_KEY", "BRIGHTDATA_API_KEY", "OLOSTEP_API_KEY", "APIFY_TOKEN"):
        monkeypatch.setattr(app_config, name, None)
    monkeypatch.setattr(app_config, "APIFY_MCP_URL", "")
    monkeypatch.setattr(app_config, "FIRECRAWL_MCP", False)
    return monkeypatch


def test_no_keys_no_web_tools(keys: pytest.MonkeyPatch) -> None:
    assert web.web_tools() == []
    assert not {t.tool_name for t in build_core_tools(PROJECT_TOOLS_DIR)} & set(VENDED)


def test_each_provider_joins_with_its_key(keys: pytest.MonkeyPatch) -> None:
    keys.setattr(app_config, "TAVILY_API_KEY", "set")
    assert tuple(t.tool_name for t in web.web_tools()) == web.TAVILY_TOOL_NAMES
    keys.setattr(app_config, "EXA_API_KEY", "set")
    keys.setattr(app_config, "BRIGHTDATA_API_KEY", "set")
    assert tuple(t.tool_name for t in web.web_tools()) == VENDED
    keys.setattr(app_config, "APIFY_TOKEN", "set")
    assert tuple(t.tool_name for t in web.web_tools()) == (*VENDED, "places_search")


def test_every_agent_tool_set_carries_them(keys: pytest.MonkeyPatch) -> None:
    for name in ("TAVILY_API_KEY", "EXA_API_KEY", "BRIGHTDATA_API_KEY"):
        keys.setattr(app_config, name, "set")
    assert set(VENDED) <= {t.tool_name for t in build_core_tools(PROJECT_TOOLS_DIR)}
    assert set(VENDED) <= {t.tool_name for t in build_core_tools(PROJECT_TOOLS_DIR, names=DOCUMENT_TOOL_NAMES)}
    assert set(VENDED) <= {t.tool_name for t in live_host_tools(PROJECT_TOOLS_DIR)}
    assert set(research_mcp_servers()) == {"tavily", "exa", "brightdata"}


def test_http_request_is_strands_vended_tool() -> None:
    from strands.vended_tools import http_request

    assert http_request in build_core_tools(PROJECT_TOOLS_DIR)
    assert http_request in live_host_tools(PROJECT_TOOLS_DIR)


def test_olostep_names() -> None:
    assert web.is_web_tool("olostep_answers") and web.is_web_tool("tavily_search") and web.is_web_tool("places_search") and web.is_web_tool("apify_call-actor") and not web.is_web_tool("brave_answer")
    assert web.is_web_tool("olostep_answers") and web.is_web_tool("tavily_search") and web.is_web_tool("places_search") and web.is_web_tool("firecrawl_scrape") and not web.is_web_tool("brave_answer")
    assert web.is_web_tool("olostep_answers") and web.is_web_tool("tavily_search") and web.is_web_tool("places_search") and not web.is_web_tool("brave_answer")



def test_olostep_api_calls_only_documented_endpoints(keys: pytest.MonkeyPatch) -> None:
    import asyncio

    assert web.olostep_tools() == []
    refused = asyncio.run(web.olostep_api("POST", "/v1/monitors"))
    assert refused["status"] == "error" and "not a documented Olostep endpoint" in refused["content"][0]["text"]
    assert asyncio.run(web.olostep_api("PATCH", "/v1/scrapes/x"))["status"] == "error"
    assert web.is_web_tool("olostep_api")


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
    keys.setattr(web, "_apify", web.HostedMCP(web.APIFY_PREFIX, tool_filters={"allowed": list(web.APIFY_CORE_TOOLS)}))
    try:
        names = [t.tool_name for t in web.web_tools()]
    finally:
        web._apify._client.stop(None, None, None)  # pyright: ignore[reportPrivateUsage, reportOptionalMemberAccess]
    assert names == ["places_search", *(f"apify_{name}" for name in web.APIFY_CORE_TOOLS)]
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
