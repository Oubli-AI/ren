"""``core/web_tools.py``: the research agent and the Crawl4AI, Quickwit, Semantic Scholar and Firecrawl MCP clients."""

from __future__ import annotations

import asyncio
import time

import pytest
from fastmcp import FastMCP
from fastmcp.server.auth import StaticTokenVerifier
from fastmcp.utilities.tests import run_server_in_process
from strands.types.tools import AgentTool

from agent.api.core import config as app_config
from agent.api.core import web_tools as web
from agent.api.core.live_tools import live_host_tools
from agent.api.core.panel_agent import PROJECT_TOOLS_DIR
from agent.api.core.panel_tools import (
    DOCUMENT_TOOL_NAMES, UNFUNDED_TOOL_NAMES, PanelToolCatalog, build_core_tools, create_tool_catalog, scan_vendored_tools,
)


@pytest.fixture
def keys(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", None)
    monkeypatch.setattr(app_config, "ASTA_API_KEY", None)
    monkeypatch.setattr(app_config, "ASTA_MCP_URL", "")
    monkeypatch.setattr(app_config, "QUICKWIT_URL", "")
    monkeypatch.setattr(app_config, "CRAWL4AI_URL", "")
    monkeypatch.setattr(app_config, "FIRECRAWL_MCP", False)
    monkeypatch.setattr(app_config, "DEEPGRAM_API_KEY", "")
    return monkeypatch


def names(tools: list[AgentTool]) -> list[str]:
    return [t.tool_name for t in tools]


def test_every_agent_tool_set_searches_where_the_search_models_key_is_set(keys: pytest.MonkeyPatch) -> None:
    def tool_sets() -> list[list[str]]:
        return [names(web.web_tools()), names(build_core_tools(PROJECT_TOOLS_DIR)),
                names(build_core_tools(PROJECT_TOOLS_DIR, names=DOCUMENT_TOOL_NAMES)), names(live_host_tools(PROJECT_TOOLS_DIR))]

    assert not any("research_agent" in tools for tools in tool_sets())
    keys.setattr(app_config, "MISTRAL_API_KEY", "set")
    assert all(tools.count("research_agent") == 1 for tools in tool_sets())


def test_deepgrams_server_and_skills_reach_every_agent(keys: pytest.MonkeyPatch) -> None:
    from agent.api.core import provider_clients
    from agent.api.core.use_skill import library_skills

    assert web.deepgram_client(wait=False) is None
    opened: list[object] = []
    keys.setattr(provider_clients, "get_mcp_client", lambda key, factory, *, wait: opened.append(key) or factory())
    keys.setattr(app_config, "DEEPGRAM_API_KEY", "set")
    assert [client._prefix for client in web.hosted_web_clients() if client._prefix == web.DEEPGRAM_PREFIX]
    assert ("deepgram", "set") in opened
    found = {skill.name for skill in library_skills() if skill.path is not None and "deepgram" in skill.path.parts}
    assert len(found) == 13 and "text-to-speech" in found and "setup-mcp" not in found


def test_hosted_servers_are_quickwit_and_semantic_scholar(keys: pytest.MonkeyPatch) -> None:
    assert web.hosted_web_mcp_servers() == {}
    keys.setattr(app_config, "QUICKWIT_URL", "http://quickwit:7280")
    keys.setattr(app_config, "ASTA_MCP_URL", "https://asta-tools.allen.ai/mcp/v1")
    assert web.hosted_web_mcp_servers() == {
        web.QUICKWIT_PREFIX: {"url": "http://quickwit:7280/mcp"},
        web.SEMANTIC_SCHOLAR_PREFIX: {"url": "https://asta-tools.allen.ai/mcp/v1", "headers": {}},
    }, "Semantic Scholar needs no key"
    keys.setattr(app_config, "ASTA_API_KEY", "set")
    assert web.hosted_web_mcp_servers()[web.SEMANTIC_SCHOLAR_PREFIX]["headers"] == {"x-api-key": "set"}


def crawl4ai_server(host: str, port: int) -> None:
    """A server that speaks as Crawl4AI's does: MCP over SSE at ``/mcp/sse``, for the one token, with more tools than ``md``."""
    server = FastMCP("crawl4ai stand-in", auth=StaticTokenVerifier({"token": {"client_id": "oubli", "scopes": []}}))

    @server.tool
    def md(url: str, q: str | None = None) -> str:
        return f"{url} about {q}"

    @server.tool
    def crawl(urls: list[str]) -> str:
        return "whole pages"

    server.run(transport="sse", host=host, port=port, path="/mcp/sse", show_banner=False)


def test_every_agent_reads_pages_with_crawl4ais_own_tool(keys: pytest.MonkeyPatch) -> None:
    from agent.api.core.provider_clients import connected_mcp_clients

    assert web.hosted_web_clients() == [], "none without its address"
    with run_server_in_process(crawl4ai_server) as url:
        keys.setattr(app_config, "CRAWL4AI_URL", url)
        keys.setattr(app_config, "CRAWL4AI_API_TOKEN", "token")
        try:
            [client] = connected_mcp_clients(web.hosted_web_clients())
            tools = client.list_tools_sync()
            assert names(list(tools)) == ["crawl4ai_md"]
            read = client.call_tool_sync("t1", "md", {"url": "https://trek.com", "q": "bikes"})
            assert read["status"] == "success" and "https://trek.com about bikes" in str(read["content"])
        finally:
            web.close_pooled_web_clients()


def test_the_catalog_leaves_out_tools_whose_services_refuse_us() -> None:
    found = {entry["name"] for entry in scan_vendored_tools(PROJECT_TOOLS_DIR)}
    assert set(UNFUNDED_TOOL_NAMES) <= found
    catalog = PanelToolCatalog(tools=[])
    listing = asyncio.run(create_tool_catalog(catalog, PROJECT_TOOLS_DIR)(action="search", query="exa"))
    assert not any(name in str(listing) for name in UNFUNDED_TOOL_NAMES)


def test_http_request_is_strands_vended_tool() -> None:
    from strands.vended_tools import http_request

    assert http_request in build_core_tools(PROJECT_TOOLS_DIR)
    assert http_request in live_host_tools(PROJECT_TOOLS_DIR)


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

    keys.setattr(app_config, "QUICKWIT_URL", "https://quickwit.invalid")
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


def test_the_chat_agents_are_told_of_crawl4ai_only_when_they_have_it() -> None:
    from agent.api.endpoints.chat import _system_prompt_base

    assert "crawl4ai_md" not in _system_prompt_base(live=False) + _system_prompt_base(live=True)
    assert web.page_reading([f"{web.CRAWL4AI_PREFIX}_md", "http_request"]) == web.READ_PAGES
    assert web.page_reading(["http_request"]) == ""
