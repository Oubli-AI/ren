"""Web search and reading tools for every Oubli agent, Brave's own MCP server among them (``config.brave_tools_enabled``).

Exa uses Strands Harness's native ``exa_web_search`` tool plus Exa's hosted MCP server (``https://mcp.exa.ai/mcp``),
and Bright Data uses its hosted MCP server (``https://mcp.brightdata.com/mcp``), each via Strands' native
``MCPClient``. ``places_search`` finds places on Google Maps through Apify (``core/web_search.apify_places``,
``APIFY_TOKEN``), for local stores and businesses. Apify's hosted MCP server (``APIFY_MCP_URL``, ``APIFY_TOKEN`` as its
bearer) is a Strands ``MCPClient`` each agent owns, its tools prefixed ``apify_`` (``apify_search-actors``,
``apify_call-actor``, one tool per Actor in the URL). Firecrawl's hosted MCP server
(https://mcp.firecrawl.dev/v2/mcp-oauth) signs in with OAuth: FastMCP's ``OAuth`` is the client's ``auth_provider``, its
tokens kept on disk, and its tools are prefixed ``firecrawl_``. Each provider joins only where its key (for Firecrawl,
``RON_FIRECRAWL_MCP=1`` and a sign-in) is set. Quickwit's own MCP server (quickwit.io/docs/reference/mcp-api), at
``RON_QUICKWIT_URL``, searches Oubli's indexes: scholarly works, entertainment and places. Ai2's MCP server over
Semantic Scholar's papers (allenai.org/asta/resources/mcp) needs no key; ``ASTA_API_KEY`` raises its limit. Deepgram's
own MCP server (github.com/deepgram/mcp) runs over stdio, its tools prefixed ``deepgram_``.
"""

from __future__ import annotations

import asyncio
import threading
from typing import Any

from collections.abc import Callable

from strands import tool
from strands.tools.mcp import MCPClient, MCPServerConfig
from strands.tools.mcp.mcp_tasks import DEFAULT_TASK_CONFIG
from strands.types.tools import AgentTool

from agent.api.core import config as app_config
from agent.api.core.brave_search import FeedLocation
from agent.api.core.web_search import WebSearchError, apify_places

#: The inline web tools' names and hosted MCP prefixes.
EXA_TOOL_NAMES: tuple[str, ...] = ("web_search",)
EXA_PREFIX = "exa"
BRIGHT_DATA_PREFIX = "brightdata"
APIFY_TOOL_NAMES: tuple[str, ...] = ("places_search",)
APIFY_PREFIX = "apify"

#: The Apify tools every agent carries: Apify's own Actor workflow (``call-actor``'s description: search-actors to find
#: an Actor, fetch-actor-details for its input schema, call-actor to run it, get-actor-run and get-dataset-items for
#: the results, send-server-actor-request for a Server Actor). call-actor runs any Actor, so the URL's Actors stay
#: usable. The server's full list (61 tools, ~522,000 characters of schemas, ~130,000 tokens) went with every model
#: call of every agent (measured 2026-12-05); its other tools are the catalog server ``apify`` (``APIFY_SERVER``).
APIFY_CORE_TOOLS: tuple[str, ...] = (
    "search-actors", "fetch-actor-details", "call-actor", "get-actor-run", "get-dataset-items",
    "send-server-actor-request",
)
#: The tool catalog's name for the rest of Apify's tools, staged with ``tool_catalog(action="load", name="apify")``.
APIFY_SERVER = "apify"
#: Told to an agent that can stage it (the panel composition).
APIFY_PROMPT = f"""

## Apify
apify_search-actors finds an Actor, apify_fetch-actor-details gives its input schema and apify_call-actor runs any Actor
(results: apify_get-actor-run, apify_get-dataset-items). Apify's other tools (each listed Actor's own tool, runs,
storage, tasks, schedules, builds, versions, the Apify API) load once with tool_catalog(action="load", name="{APIFY_SERVER}")."""

FIRECRAWL_PREFIX = "firecrawl"
QUICKWIT_PREFIX = "quickwit"
SEMANTIC_SCHOLAR_PREFIX = "semantic_scholar"
#: Told to every agent that has Quickwit's tools: Quickwit scores by relevance only when a query asks for it
#: (quickwit.io/docs/overview/concepts/querying#scoring).
QUICKWIT_PROMPT = """

quickwit_search ranks its results only when its body has "sort": ["_score"].""" if app_config.QUICKWIT_URL else ""

#: Brave's own MCP server (github.com/brave/brave-search-mcp-server), run over stdio as its README shows.
BRAVE_MCP_SERVER = "@brave/brave-search-mcp-server@2.2.0"

DEEPGRAM_PREFIX = "deepgram"
#: Deepgram's own MCP server, run by uv in its own environment (it needs a newer MCP SDK than Strands does), from its
#: repository: the release on PyPI (0.1.1) doesn't start with the MCP SDK it installs (checked 2026-12-23).
DEEPGRAM_MCP_SERVER = "git+https://github.com/deepgram/mcp@561b9872301d9fb0ce67815c69c31b8c831b239d"


def is_web_tool(name: str) -> bool:
    """True for a tool ``web_tools()`` or ``hosted_web_clients()`` gives."""
    return (
        name in EXA_TOOL_NAMES or name in APIFY_TOOL_NAMES
        or name.startswith((f"{EXA_PREFIX}_", f"{BRIGHT_DATA_PREFIX}_", f"{APIFY_PREFIX}_", f"{FIRECRAWL_PREFIX}_",
                            f"{QUICKWIT_PREFIX}_", f"{SEMANTIC_SCHOLAR_PREFIX}_", f"{DEEPGRAM_PREFIX}_"))
    )


def configured_vended_names() -> tuple[str, ...]:
    """The names of the inline web tools whose keys are set."""
    return (
        *(EXA_TOOL_NAMES if app_config.EXA_API_KEY else ()),
        *(APIFY_TOOL_NAMES if app_config.APIFY_TOKEN else ()),
    )


@tool
async def places_search(
    query: str,
    location: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    radius_km: float = 5.0,
    count: int = 10,
) -> dict[str, Any]:
    """Find places on Google Maps (stores, restaurants, services, businesses) with their address, rating, review
    count, phone, website, price level and today's hours, through Apify's Google Maps Scraper.

    Args:
        query: What to look for, as typed in Google Maps (e.g. "bike shop", "Trek dealer").
        location: Optional place name to search in (e.g. "Austin, Texas"); city and country work best.
        latitude: Optional latitude to search around (with ``longitude``), in place of ``location``.
        longitude: Optional longitude to search around (with ``latitude``).
        radius_km: Radius around the coordinates, in kilometres (default 5).
        count: Number of places to return (1-20, default 10).
    """
    near = FeedLocation(latitude=latitude, longitude=longitude, location=location, radius_m=radius_km * 1000)
    try:
        places = await apify_places(query, max(1, min(count, 20)), near)
    except WebSearchError as error:
        return {"status": "error", "content": [{"text": f"places_search {error.code}: {error}"}]}
    return {"query": query, "results": [item.model_dump(exclude_none=True) for item in places]}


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
    """Native Exa ``web_search`` (``strands_harness.tools.web_search``) and ``places_search``, each where its key is set
    (hosted Exa, Bright Data, Brave, Apify and Firecrawl MCP servers live in ``hosted_web_clients``)."""
    tools: list[AgentTool] = []
    if app_config.EXA_API_KEY:
        from strands_harness.tools.web_search import exa_web_search

        tools.append(exa_web_search)
    if app_config.APIFY_TOKEN:
        tools.append(places_search)
    return tools


def close_pooled_web_clients() -> None:
    """Release the lifespan consumer on hosted web ``MCPClient``s during server shutdown."""
    from agent.api.core.provider_clients import evict_mcp_clients

    evict_mcp_clients(lambda key: bool(key) and key[0] in ("apify", "firecrawl", "brave", "exa", "brightdata", "quickwit", "semantic_scholar", "deepgram"))


def brave_servers() -> dict[str, MCPServerConfig]:
    """Brave's own MCP server, once per Brave key: the Search key serves every tool but ``brave_answers`` and the Answers
    key serves ``brave_answers`` (the README's ``BRAVE_API_KEY``, ``BRAVE_MCP_ENABLED_TOOLS`` and
    ``BRAVE_MCP_DISABLED_TOOLS``), as stdio ``MCPServerConfig``s; none unless ``RON_BRAVE_TOOLS=1``."""
    def server(key: str, env: dict[str, str]) -> MCPServerConfig:
        return {"command": "npx", "args": ["-y", BRAVE_MCP_SERVER, "--transport", "stdio"],
                "env": {"BRAVE_API_KEY": key, **env}}

    servers: dict[str, MCPServerConfig] = {}
    if not app_config.brave_tools_enabled():
        return servers
    answers_key = app_config.BRAVE_ANSWERS_API_KEY
    if app_config.BRAVE_SEARCH_API_KEY:
        servers["brave"] = server(app_config.BRAVE_SEARCH_API_KEY,
                                  {"BRAVE_MCP_DISABLED_TOOLS": "brave_answers"} if answers_key else {})
    if answers_key:
        servers["brave_answers"] = server(answers_key, {"BRAVE_MCP_ENABLED_TOOLS": "brave_answers"})
    return servers


def brave_clients(*, wait: bool = True) -> list[MCPClient]:
    """``brave_servers()`` as lifespan-owned ``MCPClient``s."""
    from mcp import StdioServerParameters, stdio_client

    from agent.api.core.provider_clients import get_mcp_client

    def client(config: MCPServerConfig) -> MCPClient:
        params = StdioServerParameters(command=config["command"], args=config["args"], env=config["env"])
        return get_mcp_client(
            ("brave", tuple(sorted(config["env"].items()))),
            lambda: MCPClient(lambda: stdio_client(params), continue_on_error=True, auto_reconnect=True),
            wait=wait,
        )

    return [client(config) for config in brave_servers().values()]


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
    """Exa's and Bright Data's MCP server configs, each where its key is set, Quickwit's own, and Semantic Scholar's (Ai2's), key or not."""
    servers: dict[str, MCPServerConfig] = {}
    if app_config.EXA_API_KEY:
        servers[EXA_PREFIX] = {"url": "https://mcp.exa.ai/mcp", "headers": {"x-api-key": str(app_config.EXA_API_KEY)}}
    if app_config.BRIGHTDATA_API_KEY:
        servers[BRIGHT_DATA_PREFIX] = {"url": f"https://mcp.brightdata.com/mcp?token={app_config.BRIGHTDATA_API_KEY}"}
    if app_config.QUICKWIT_URL:
        servers[QUICKWIT_PREFIX] = {"url": f"{app_config.QUICKWIT_URL}/mcp"}
    if app_config.ASTA_MCP_URL:
        key = app_config.ASTA_API_KEY
        servers[SEMANTIC_SCHOLAR_PREFIX] = {"url": app_config.ASTA_MCP_URL, "headers": {"x-api-key": key} if key else {}}
    return servers


def hosted_web_clients(*, brave: bool = True, wait: bool = True) -> list[MCPClient]:
    """Brave's own server (``brave_clients``, while ``RON_BRAVE_TOOLS=1``; ``brave=False`` leaves it to an agent's Strands
    MCP router), Exa, Bright Data, Quickwit, Semantic Scholar, Deepgram (``deepgram_client``), Apify's core tools (``APIFY_CORE_TOOLS``) and Firecrawl as
    lifespan-owned ``MCPClient``s.

    Uses Strands' native ``auto_reconnect=True``, ``continue_on_error=True``, and ``ToolProvider``
    consumer ref-counting so every agent reuses the already-initialized remote MCP sessions and
    cached tool lists instead of repeating remote ``initialize`` + ``tools/list`` handshakes.
    """
    from agent.api.core.provider_clients import get_mcp_client

    clients: list[MCPClient] = []
    if brave:
        clients.extend(brave_clients(wait=wait))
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
    if app_config.APIFY_TOKEN and app_config.APIFY_MCP_URL:
        apify_url = str(app_config.APIFY_MCP_URL)
        apify_token = str(app_config.APIFY_TOKEN)
        clients.append(get_mcp_client(
            ("apify", apify_url, apify_token),
            lambda: MCPClient(
                url=apify_url,
                headers={"Authorization": f"Bearer {apify_token}"},
                prefix=APIFY_PREFIX,
                tasks_config=DEFAULT_TASK_CONFIG,
                continue_on_error=True,
                auto_reconnect=True,
                tool_filters={"allowed": list(APIFY_CORE_TOOLS)},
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


def apify_server_config() -> dict[str, dict[str, object]]:
    """The tool catalog's entry for the rest of Apify's tools, or nothing without ``APIFY_TOKEN`` and ``APIFY_MCP_URL``."""
    if not (app_config.APIFY_TOKEN and app_config.APIFY_MCP_URL):
        return {}
    return {APIFY_SERVER: {"url": app_config.APIFY_MCP_URL,
                           "headers": {"Authorization": f"Bearer {app_config.APIFY_TOKEN}"}}}


def apify_client_factory() -> Callable[[], MCPClient]:
    """Factory for an unstarted ``MCPClient`` on Apify's server: its tools under ``apify_``, minus the core ones every
    agent already has (``APIFY_CORE_TOOLS``), so staging it adds only the others."""

    def factory() -> MCPClient:
        return MCPClient(url=str(app_config.APIFY_MCP_URL), headers={"Authorization": f"Bearer {app_config.APIFY_TOKEN}"},
                         prefix=APIFY_PREFIX, tool_filters={"rejected": list(APIFY_CORE_TOOLS)},
                         tasks_config=DEFAULT_TASK_CONFIG)

    return factory

