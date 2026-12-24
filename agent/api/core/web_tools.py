"""Web search and reading tools for every Oubli agent.

``web_search`` is a search agent on Grok (``RON_SEARCH_AGENT_MODEL``) with xAI's own tools: web search with images, X
search, code execution and image generation (docs.x.ai/developers/tools). It is Strands' "agents as tools" pattern as its
documentation writes it, an ``Agent`` built and called inside an ``@tool``
(strandsagents.com, multi-agent, agents as tools), and joins where ``XAI_API_KEY`` is set.

The hosted MCP servers are Strands ``MCPClient``s. Quickwit's own MCP server (quickwit.io/docs/reference/mcp-api), at
``RON_QUICKWIT_URL``, searches Oubli's indexes: the web, official sites, scholarly works, entertainment and places. Ai2's MCP server over
Semantic Scholar's papers (allenai.org/asta/resources/mcp) needs no key; ``ASTA_API_KEY`` raises its limit. Firecrawl's
(https://mcp.firecrawl.dev/v2/mcp-oauth) signs in with OAuth: FastMCP's ``OAuth`` is the client's ``auth_provider``, its
tokens kept on disk, on with ``RON_FIRECRAWL_MCP=1`` and a sign-in. Deepgram's own MCP server
(github.com/deepgram/mcp) runs over stdio, its tools prefixed ``deepgram_``.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from typing import Any

from fastmcp import FastMCP
from strands import Agent, tool
from strands.tools.mcp import MCPClient, MCPServerConfig
from strands.tools.mcp.mcp_tasks import DEFAULT_TASK_CONFIG
from strands.types.tools import AgentTool

from agent.api.core import config as app_config
from agent.api.core.clock import ensure_pacific_clock

FIRECRAWL_PREFIX = "firecrawl"
QUICKWIT_PREFIX = "quickwit"
SEMANTIC_SCHOLAR_PREFIX = "semantic_scholar"
#: Told to every agent that has Quickwit's tools: Quickwit scores by relevance only when a query asks for it
#: (quickwit.io/docs/overview/concepts/querying#scoring).
QUICKWIT_PROMPT = """

quickwit_search ranks its results only when its body has "sort": ["_score"]. Its web pages are in several indexes, searched \
together as "web*".""" if app_config.QUICKWIT_URL else ""

DEEPGRAM_PREFIX = "deepgram"
#: Deepgram's own MCP server, run by uv in its own environment (it needs a newer MCP SDK than Strands does), from its
#: repository: the release on PyPI (0.1.1) doesn't start with the MCP SDK it installs (checked 2026-12-23).
DEEPGRAM_MCP_SERVER = "git+https://github.com/deepgram/mcp@561b9872301d9fb0ce67815c69c31b8c831b239d"

#: What the search agent is told; which of xAI's tools it runs, and how often, is its own choice.
SEARCH_PROMPT = (
    "You search for another agent. Answer its question from what your tools find, in plain text, "
    "with the link of the source beside each fact."
)

#: ``web_search`` for the ElevenLabs agents, which connect to it as an MCP server
#: (elevenlabs.io/docs/eleven-agents/customization/tools/mcp). Mounted at ``/search/mcp``.
search_mcp = FastMCP("oubli-search")


#: What both ``web_search`` tools tell the model.
SEARCH_DESCRIPTION = """Search the web and X (Twitter) through a search agent that runs the searches, reads the pages and
answers with its sources' links."""


def _search_agent() -> Agent:
    from agent.api.core.panel_agent import build_model

    return Agent(
        model=build_model("xai", app_config.RON_SEARCH_AGENT_MODEL, hosted_web_search=True),
        system_prompt=SEARCH_PROMPT,
        plugins=ensure_pacific_clock(),
        callback_handler=None,
        load_tools_from_directory=False,
    )


@tool(description=SEARCH_DESCRIPTION)
async def web_search(query: str) -> AsyncGenerator[Any, None]:
    """Search the web and X (Twitter).

    Strands' tool streaming (strandsagents.com, tools, custom tools, "Tool Streaming"): each event of the search agent
    is yielded as it comes, so its progress streams to the screen, and the last yielded value is the tool's result.
    Every agent runs it in the background (Strands' ``always`` policy), where its stream reaches the callback handler.

    Args:
        query: What to find out, in full: the question, and any place, date or site it depends on.
    """
    result = None
    async for event in _search_agent().stream_async(query):
        result = event.get("result", result)
        yield event
    yield str(result)


@search_mcp.tool(name="web_search", description=SEARCH_DESCRIPTION)
async def search_for_mcp(query: str) -> str:
    """``web_search`` for the ElevenLabs agents' MCP connection, which takes the answer whole.

    Args:
        query: What to find out, in full: the question, and any place, date or site it depends on.
    """
    return str(await _search_agent().invoke_async(query))


def search_in_background(policy: Any) -> Any:
    """An agent's ``background_tasks`` with Grok's ``web_search`` always in the background, Strands' ``always`` policy
    (strandsagents.com, tools, background tasks: "Matching tools run in the background"). ``False`` stays off; with no
    ``agentic`` list the SDK lets the model choose for every other tool."""
    if policy is False:
        return False
    resolved = dict(policy) if isinstance(policy, dict) else {}
    resolved["always"] = list(dict.fromkeys([*resolved.get("always", []), "web_search"]))
    return resolved


def _firecrawl_oauth() -> Any:
    """FastMCP's OAuth for Firecrawl, its tokens in ``RON_FIRECRAWL_OAUTH_DIR`` (refreshed there as they expire)."""
    from fastmcp.client.auth import OAuth
    from key_value.aio.stores.filetree import (
        FileTreeStore,
        FileTreeV1CollectionSanitizationStrategy,
        FileTreeV1KeySanitizationStrategy,
    )

    folder = app_config.FIRECRAWL_OAUTH_DIR
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    store = FileTreeStore(
        data_directory=folder,
        key_sanitization_strategy=FileTreeV1KeySanitizationStrategy(folder),
        collection_sanitization_strategy=FileTreeV1CollectionSanitizationStrategy(folder),
    )
    return OAuth(app_config.FIRECRAWL_MCP_URL, client_name="Oubli", token_storage=store)


def firecrawl_sign_in() -> None:
    """Sign in to Firecrawl in the browser once; the agents' client then uses (and refreshes) the stored tokens."""
    from fastmcp import Client

    async def sign_in() -> None:
        async with Client(app_config.FIRECRAWL_MCP_URL, auth=_firecrawl_oauth()) as client:
            await client.ping()

    asyncio.run(sign_in())


def web_tools() -> list[AgentTool]:
    """``web_search``, where ``XAI_API_KEY`` is set."""
    from agent.api.core.panel_agent import provider_api_key

    return [web_search] if provider_api_key("xai") else []


def close_pooled_web_clients() -> None:
    """Release the lifespan consumer on hosted web ``MCPClient``s during server shutdown."""
    from agent.api.core.provider_clients import evict_mcp_clients

    evict_mcp_clients(lambda key: bool(key) and key[0] in ("firecrawl", "quickwit", "semantic_scholar", "deepgram"))


def deepgram_client(*, wait: bool = True) -> MCPClient | None:
    """Deepgram's own MCP server as a lifespan-owned ``MCPClient``; none without ``DEEPGRAM_API_KEY``."""
    from mcp import StdioServerParameters, stdio_client

    from agent.api.core.provider_clients import get_mcp_client

    key = app_config.DEEPGRAM_API_KEY
    if not key:
        return None
    params = StdioServerParameters(command="uvx", args=["--from", DEEPGRAM_MCP_SERVER, "deepgram-mcp"], env={"DEEPGRAM_API_KEY": key})
    return get_mcp_client(
        ("deepgram", key),
        lambda: MCPClient(lambda: stdio_client(params), prefix=DEEPGRAM_PREFIX, continue_on_error=True,
                          auto_reconnect=True),
        wait=wait,
    )


def hosted_web_mcp_servers() -> dict[str, MCPServerConfig]:
    """Quickwit's own MCP server and Semantic Scholar's (Ai2's), key or not."""
    servers: dict[str, MCPServerConfig] = {}
    if app_config.QUICKWIT_URL:
        servers[QUICKWIT_PREFIX] = {"url": f"{app_config.QUICKWIT_URL}/mcp"}
    if app_config.ASTA_MCP_URL:
        key = app_config.ASTA_API_KEY
        servers[SEMANTIC_SCHOLAR_PREFIX] = {"url": app_config.ASTA_MCP_URL, "headers": {"x-api-key": key} if key else {}}
    return servers


def hosted_web_clients(*, wait: bool = True) -> list[MCPClient]:
    """Quickwit, Semantic Scholar, Firecrawl and Deepgram (``deepgram_client``) as lifespan-owned ``MCPClient``s.

    Uses Strands' native ``auto_reconnect=True``, ``continue_on_error=True``, and ``ToolProvider``
    consumer ref-counting so every agent reuses the already-initialized remote MCP sessions and
    cached tool lists instead of repeating remote ``initialize`` + ``tools/list`` handshakes.
    """
    from agent.api.core.provider_clients import get_mcp_client

    clients: list[MCPClient] = []
    deepgram = deepgram_client(wait=wait)
    if deepgram is not None:
        clients.append(deepgram)
    for name, server in hosted_web_mcp_servers().items():
        url = str(server["url"])
        headers = dict(server.get("headers") or {})
        cache_key = (name, url, tuple(sorted(headers.items())))
        clients.append(get_mcp_client(
            cache_key,
            lambda url=url, headers=headers, prefix=name: MCPClient(
                url=url,
                headers=headers or None,
                prefix=prefix,
                continue_on_error=True,
                auto_reconnect=True,
            ),
            wait=wait,
        ))
    if app_config.FIRECRAWL_MCP:
        fc_url = str(app_config.FIRECRAWL_MCP_URL)
        fc_dir = str(app_config.FIRECRAWL_OAUTH_DIR)
        clients.append(get_mcp_client(
            ("firecrawl", fc_url, fc_dir),
            lambda: MCPClient(
                url=fc_url,
                auth_provider=_firecrawl_oauth(),
                prefix=FIRECRAWL_PREFIX,
                tasks_config=DEFAULT_TASK_CONFIG,
                continue_on_error=True,
                auto_reconnect=True,
            ),
            wait=wait,
        ))
    return clients
