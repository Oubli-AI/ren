"""Web search and reading tools for every Ren agent, including direct Brave Search and Answers REST tools
(``config.brave_tools_enabled``).

Exa uses Strands Harness's native ``exa_web_search`` tool plus Exa's hosted MCP server (``https://mcp.exa.ai/mcp``),
and Bright Data uses its hosted MCP server (``https://mcp.brightdata.com/mcp``), each via Strands' native
``MCPClient``. ``places_search`` finds places on Google Maps through Apify (``core/web_search.apify_places``,
``APIFY_TOKEN``), for local stores and businesses. Apify's hosted MCP server (``APIFY_MCP_URL``, ``APIFY_TOKEN`` as its
bearer) is a Strands ``MCPClient`` each agent owns, its tools prefixed ``apify_`` (``apify_search-actors``,
``apify_call-actor``, one tool per Actor in the URL). Firecrawl's hosted MCP server
(https://mcp.firecrawl.dev/v2/mcp-oauth) signs in with OAuth: FastMCP's ``OAuth`` is the client's ``auth_provider``, its
tokens kept on disk, and its tools are prefixed ``firecrawl_``. Brave's 7 tools call Brave's REST API directly through
the shared ``BraveClient`` / ``BraveAnswersClient`` singletons. Each provider joins only where its key (for Firecrawl,
``RON_FIRECRAWL_MCP=1`` and a sign-in; for Brave, ``RON_BRAVE_TOOLS=1``) is set.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any, Literal

from strands import tool
from strands.tools.mcp import MCPClient, MCPServerConfig
from strands.tools.mcp.mcp_tasks import DEFAULT_TASK_CONFIG
from strands.types.tools import AgentTool

from agent.api.core import config as app_config
from agent.api.core.brave_answers_tool import answers_client
from agent.api.core.brave_search import (
    MAX_POI_IDS,
    BraveSearchError,
    FeedLocation,
    brave_search_client,
)
from agent.api.core.web_search import WebSearchError, apify_places

#: The inline web tools' names and hosted MCP prefixes.
EXA_TOOL_NAMES: tuple[str, ...] = ("web_search",)
EXA_PREFIX = "exa"
BRIGHT_DATA_PREFIX = "brightdata"
APIFY_TOOL_NAMES: tuple[str, ...] = ("places_search",)
APIFY_PREFIX = "apify"
BRAVE_SEARCH_TOOL_NAMES: tuple[str, ...] = (
    "brave_web_search",
    "brave_local_search",
    "brave_news_search",
    "brave_video_search",
    "brave_image_search",
    "brave_llm_context",
)
BRAVE_ANSWERS_TOOL_NAMES: tuple[str, ...] = ("brave_answers",)
BRAVE_TOOL_NAMES: tuple[str, ...] = (*BRAVE_SEARCH_TOOL_NAMES, *BRAVE_ANSWERS_TOOL_NAMES)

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


def is_web_tool(name: str) -> bool:
    """True for a tool ``web_tools()`` or ``hosted_web_clients()`` gives."""
    return (
        name in EXA_TOOL_NAMES
        or name in APIFY_TOOL_NAMES
        or name in BRAVE_TOOL_NAMES
        or name.startswith((f"{EXA_PREFIX}_", f"{BRIGHT_DATA_PREFIX}_", f"{APIFY_PREFIX}_", f"{FIRECRAWL_PREFIX}_"))
    )


def configured_vended_names() -> tuple[str, ...]:
    """The names of the inline web tools whose keys are set."""
    brave_on = app_config.brave_tools_enabled()
    return (
        *(EXA_TOOL_NAMES if app_config.EXA_API_KEY else ()),
        *(APIFY_TOOL_NAMES if app_config.APIFY_TOKEN else ()),
        *(BRAVE_SEARCH_TOOL_NAMES if brave_on and app_config.BRAVE_SEARCH_API_KEY else ()),
        *(BRAVE_ANSWERS_TOOL_NAMES if brave_on and app_config.BRAVE_ANSWERS_API_KEY else ()),
    )


def _brave_error(tool_name: str, error: BraveSearchError) -> dict[str, Any]:
    return {"status": "error", "content": [{"text": f"{tool_name} {error.code}: {error}"}]}


@tool
async def brave_web_search(
    query: str,
    count: int = 10,
    offset: int = 0,
    freshness: Literal["", "pd", "pw", "pm", "py"] = "",
    country: str = "US",
    safesearch: Literal["off", "moderate", "strict"] = "moderate",
    extra_snippets: bool = True,
) -> dict[str, Any]:
    """Search the web and discussions using Brave Search REST API.

    Args:
        query: Search query string.
        count: Number of results to return (1-20, default 10).
        offset: Zero-based pagination offset (0-9, default 0).
        freshness: Optional time filter: "" (any time), "pd" (past day), "pw" (week), "pm" (month), "py" (year).
        country: Two-letter country code (default "US").
        safesearch: Safe search level: "off", "moderate", or "strict".
        extra_snippets: Include additional page excerpt snippets when available.
    """
    try:
        items = await brave_search_client().web(
            query,
            count=max(1, min(count, 20)),
            offset=max(0, min(offset, 9)),
            freshness=freshness or None,
            country=country,
            safesearch=safesearch,
            extra_snippets=extra_snippets,
        )
    except BraveSearchError as error:
        return _brave_error("brave_web_search", error)
    return {"query": query, "results": [item.model_dump(exclude_none=True) for item in items]}


@tool
async def brave_local_search(
    query: str,
    location: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
    radius_km: float = 5.0,
    count: int = 10,
    enrich_details: bool = True,
) -> dict[str, Any]:
    """Search local businesses and points of interest with Brave Local Search, falling back to web search if none match.

    Args:
        query: Local search query (e.g. "coffee shops", "hardware store").
        location: Optional city or address string (e.g. "Austin, TX").
        latitude: Optional latitude to search around (with longitude).
        longitude: Optional longitude to search around (with latitude).
        radius_km: Search radius in kilometres (default 5.0).
        count: Number of results to return (1-20, default 10).
        enrich_details: Fetch POI details and AI descriptions for matched place IDs.
    """
    loc = location.strip() or None
    clamped = max(1, min(count, 20))
    client = brave_search_client()
    try:
        places = await client.places(
            query,
            latitude=latitude,
            longitude=longitude,
            location=loc,
            count=clamped,
            radius=radius_km * 1000.0 if radius_km > 0 else None,
        )
        if not places:
            fallback_query = f"{query} {loc}" if loc else query
            fallback = await client.web(fallback_query, count=clamped, extra_snippets=True)
            return {
                "query": query,
                "source": "web_fallback",
                "results": [item.model_dump(exclude_none=True) for item in fallback],
            }
        if enrich_details:
            ids = [
                str(pid)
                for item in places
                if (pid := ((item.place or {}).get("place_id") or item.id.removeprefix("place:")))
            ][:MAX_POI_IDS]
            if ids:
                details = await client.poi_details(ids)
                if details:
                    return {"query": query, "source": "local", "results": details}
        return {
            "query": query,
            "source": "local",
            "results": [item.model_dump(exclude_none=True) for item in places],
        }
    except BraveSearchError as error:
        return _brave_error("brave_local_search", error)


@tool
async def brave_news_search(
    query: str,
    count: int = 10,
    freshness: Literal["", "pd", "pw", "pm", "py"] = "",
    country: str = "US",
    safesearch: Literal["off", "moderate", "strict"] = "moderate",
) -> dict[str, Any]:
    """Search recent news articles using Brave News Search REST API.

    Args:
        query: News search query.
        count: Number of articles to return (1-50, default 10).
        freshness: Optional time filter: "" (any time), "pd" (past day), "pw" (week), "pm" (month), "py" (year).
        country: Two-letter country code (default "US").
        safesearch: Safe search level: "off", "moderate", or "strict".
    """
    try:
        items = await brave_search_client().news(
            query,
            count=max(1, min(count, 50)),
            freshness=freshness or None,
            country=country,
            safesearch=safesearch,
        )
    except BraveSearchError as error:
        return _brave_error("brave_news_search", error)
    return {"query": query, "results": [item.model_dump(exclude_none=True) for item in items]}


@tool
async def brave_video_search(
    query: str,
    count: int = 10,
    freshness: Literal["", "pd", "pw", "pm", "py"] = "",
    country: str = "US",
    safesearch: Literal["off", "moderate", "strict"] = "moderate",
) -> dict[str, Any]:
    """Search videos using Brave Video Search REST API.

    Args:
        query: Video search query.
        count: Number of videos to return (1-50, default 10).
        freshness: Optional time filter: "" (any time), "pd" (past day), "pw" (week), "pm" (month), "py" (year).
        country: Two-letter country code (default "US").
        safesearch: Safe search level: "off", "moderate", or "strict".
    """
    try:
        items = await brave_search_client().videos(
            query,
            count=max(1, min(count, 50)),
            freshness=freshness or None,
            country=country,
            safesearch=safesearch,
        )
    except BraveSearchError as error:
        return _brave_error("brave_video_search", error)
    return {"query": query, "results": [item.model_dump(exclude_none=True) for item in items]}


@tool
async def brave_image_search(
    query: str,
    count: int = 10,
    country: str = "US",
    safesearch: Literal["off", "moderate", "strict"] = "strict",
) -> dict[str, Any]:
    """Search images using Brave Image Search REST API.

    Args:
        query: Image search query.
        count: Number of images to return (1-50, default 10).
        country: Two-letter country code (default "US").
        safesearch: Safe search level: "off", "moderate", or "strict".
    """
    try:
        items = await brave_search_client().images(
            query,
            count=max(1, min(count, 50)),
            country=country,
            safesearch=safesearch,
        )
    except BraveSearchError as error:
        return _brave_error("brave_image_search", error)
    return {"query": query, "results": [item.model_dump(exclude_none=True) for item in items]}


@tool
async def brave_llm_context(
    query: str,
    count: int = 20,
    max_urls: int = 20,
    max_tokens: int = 8192,
    country: str = "US",
) -> dict[str, Any]:
    """Fetch grounded page excerpts for LLM synthesis using Brave's ``/llm/context`` endpoint.

    Args:
        query: Search query to ground.
        count: Candidate result count (1-50, default 20).
        max_urls: Maximum number of source URLs to include (1-50, default 20).
        max_tokens: Approximate maximum token budget for returned context (256-32768, default 8192).
        country: Two-letter country code (default "US").
    """
    try:
        body = await brave_search_client().llm_context(
            query,
            count=max(1, min(count, 50)),
            maximum_number_of_urls=max(1, min(max_urls, 50)),
            maximum_number_of_tokens=max(256, min(max_tokens, 32768)),
            country=country,
        )
    except BraveSearchError as error:
        return _brave_error("brave_llm_context", error)
    return body if "query" in body else {"query": query, **body}


@tool
async def brave_answers(
    query: str,
    model: Literal["brave", "brave-pro"] = "brave",
    country: str = "us",
    language: str = "en",
    enable_citations: bool = True,
    enable_research: bool = False,
) -> dict[str, Any]:
    """Ask Brave Answers for a grounded answer with optional citations or multi-step research.

    Args:
        query: Question to answer.
        model: Answers model: "brave" (fast) or "brave-pro" (higher quality).
        country: Two-letter lowercase country code (default "us").
        language: Two-letter language code (default "en").
        enable_citations: Return source citations (automatically disabled when enable_research is True).
        enable_research: Run slower multi-step deep research mode.
    """
    try:
        answer = await answers_client().answer(
            query,
            model=model,
            country=country,
            language=language,
            enable_citations=enable_citations and not enable_research,
            enable_research=enable_research,
        )
    except BraveSearchError as error:
        return _brave_error("brave_answers", error)
    return answer.model_dump(exclude_none=True)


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
    return OAuth(app_config.FIRECRAWL_MCP_URL, client_name="Ren", token_storage=store)


def firecrawl_sign_in() -> None:
    """Sign in to Firecrawl in the browser once; the agents' client then uses (and refreshes) the stored tokens."""
    from fastmcp import Client

    async def sign_in() -> None:
        async with Client(app_config.FIRECRAWL_MCP_URL, auth=_firecrawl_oauth()) as client:
            await client.ping()

    asyncio.run(sign_in())


def web_tools() -> list[AgentTool]:
    """Native Exa ``web_search``, ``places_search``, and direct Brave REST API tools where configured
    (hosted Exa, Bright Data, Apify and Firecrawl MCP servers live in ``hosted_web_clients``)."""
    tools: list[AgentTool] = []
    if app_config.EXA_API_KEY:
        from strands_harness.tools.web_search import exa_web_search

        tools.append(exa_web_search)
    if app_config.APIFY_TOKEN:
        tools.append(places_search)
    if app_config.brave_tools_enabled():
        if app_config.BRAVE_SEARCH_API_KEY:
            tools.extend((
                brave_web_search,
                brave_local_search,
                brave_news_search,
                brave_video_search,
                brave_image_search,
                brave_llm_context,
            ))
        if app_config.BRAVE_ANSWERS_API_KEY:
            tools.append(brave_answers)
    return tools


def close_pooled_web_clients() -> None:
    """Release the lifespan consumer on hosted web ``MCPClient``s during server shutdown."""
    from agent.api.core.provider_clients import evict_mcp_clients

    evict_mcp_clients(lambda key: bool(key) and key[0] in ("apify", "firecrawl", "exa", "brightdata"))


def hosted_web_mcp_servers() -> dict[str, MCPServerConfig]:
    """Exa's and Bright Data's hosted MCP server configs, each where its key is set."""
    servers: dict[str, MCPServerConfig] = {}
    if app_config.EXA_API_KEY:
        servers[EXA_PREFIX] = {"url": "https://mcp.exa.ai/mcp", "headers": {"x-api-key": str(app_config.EXA_API_KEY)}}
    if app_config.BRIGHTDATA_API_KEY:
        servers[BRIGHT_DATA_PREFIX] = {"url": f"https://mcp.brightdata.com/mcp?token={app_config.BRIGHTDATA_API_KEY}"}
    return servers


def hosted_web_clients(*, brave: bool = True) -> list[MCPClient]:
    """Exa, Bright Data, Apify's core tools (``APIFY_CORE_TOOLS``) and Firecrawl as lifespan-owned ``MCPClient``s.

    The ``brave`` keyword argument is accepted and ignored while sibling callers migrate off Brave MCP;
    Brave now runs as direct REST ``@tool``s in ``web_tools()``.

    Uses Strands' native ``auto_reconnect=True``, ``continue_on_error=True``, and ``ToolProvider``
    consumer ref-counting so every agent reuses the already-initialized remote MCP sessions and
    cached tool lists instead of repeating remote ``initialize`` + ``tools/list`` handshakes.
    """
    del brave
    from agent.api.core.provider_clients import get_mcp_client

    clients: list[MCPClient] = []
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

