"""Web search and reading tools for every Oubli agent.

``research_agent`` is Strands' own ``subagent`` tool (``make_subagent``, its ``name`` and ``description`` set as the
SDK's parameters allow) on Mistral 5 Nano (``RON_SEARCH_AGENT_MODEL``) with the MCP servers below. Its ``agent_type`` is
the search effort, from fast to max, and it joins where the model's provider has its key.

The MCP servers are Strands ``MCPClient``s, as the harness docs connect a search provider of one's own (user-guide/harness/
tools/web-access). Crawl4AI's own server (docs.crawl4ai.com/core/self-hosting), at ``RON_CRAWL4AI_URL``, reads web pages.
Quickwit's own MCP server (quickwit.io/docs/reference/mcp-api), at
``RON_QUICKWIT_URL``, searches Oubli's indexes: the web, official sites, scholarly works, entertainment and places. Ai2's MCP server over
Semantic Scholar's papers (allenai.org/asta/resources/mcp) needs no key; ``ASTA_API_KEY`` raises its limit. Firecrawl's
(https://mcp.firecrawl.dev/v2/mcp-oauth) signs in with OAuth: FastMCP's ``OAuth`` is the client's ``auth_provider``, its
tokens kept on disk, on with ``RON_FIRECRAWL_MCP=1`` and a sign-in. Deepgram's own MCP server
(github.com/deepgram/mcp) runs over stdio, its tools prefixed ``deepgram_``.
"""

from __future__ import annotations

import asyncio
from functools import cache
from typing import Any, Final, Literal, override

import httpx
from fastmcp import FastMCP
from strands import Agent, ModelRetryStrategy
from strands.multiagent import AgentSpec, Fixed, Preset
from strands.tools.mcp import MCPClient, MCPServerConfig
from strands.tools.mcp.mcp_tasks import DEFAULT_TASK_CONFIG
from strands.types.exceptions import ContextWindowOverflowException
from strands.types.tools import AgentTool
from strands.vended_tools.subagent import make_subagent

from agent.api.core import config as app_config
from agent.api.core.clock import ensure_pacific_clock

FIRECRAWL_PREFIX = "firecrawl"
QUICKWIT_PREFIX = "quickwit"
SEMANTIC_SCHOLAR_PREFIX = "semantic_scholar"
CRAWL4AI_PREFIX = "crawl4ai"
#: Told to every agent that has Quickwit's tools: Quickwit scores by relevance only when a query asks for it
#: (quickwit.io/docs/overview/concepts/querying#scoring).
QUICKWIT_PROMPT = """

quickwit_search ranks its results only when its body has "sort": ["_score"]. Its web pages are in several indexes, searched \
together as "web*".""" if app_config.QUICKWIT_URL else ""

DEEPGRAM_PREFIX = "deepgram"
#: Deepgram's own MCP server, run by uv in its own environment (it needs a newer MCP SDK than Strands does), from its
#: repository: the release on PyPI (0.1.1) doesn't start with the MCP SDK it installs (checked 2026-12-23).
DEEPGRAM_MCP_SERVER = "git+https://github.com/deepgram/mcp@561b9872301d9fb0ce67815c69c31b8c831b239d"

#: Every agent of a team and the research agent are told this; Strands' own words for the tool are in its description
#: ("instead of one tool call per model round-trip", ``DEFAULT_PROGRAMMATIC_TOOL_CALLER_DESCRIPTION``), and no setting makes
#: a model batch its calls.
ONE_STEP: Final = ("When you have several look-ups, reads or file checks to do, write them as one `programmatic_tool_caller` "
                   "program instead of calling the tools one at a time: it runs them all in one step.")

#: In the sandbox the program runs in (pydantic-monty 0.0.23, the release strands-harness pins), a call that fails inside
#: ``asyncio.gather`` ends the whole program even where the code catches it, so one closed page would lose every other one.
#: Calls started first and awaited one by one run at once too, and each failure is caught (both in ``test_background_search.py``).
EACH_CALL: Final = ("Start all the calls first (`calls = [http_request(method=\"GET\", url=u) for u in urls]`), then await each one "
                    "in its own `try`: they run at once, and one that fails doesn't stop the others as it does in `asyncio.gather`.")

#: What the research agent is told, before its search effort; which of its tools it runs, and how often, is its own choice.
SEARCH_PROMPT = (
    "You search for another agent. Answer its question from what your tools find, in plain text, "
    "with the link of the source beside each fact. To search the live web, read the pages likeliest to answer, several at "
    "once: pages you know, websites' own search pages and open databases with the question in the address, then pages they "
    "link to. Not the result pages of search engines: they don't allow it. " + ONE_STEP + " " + EACH_CALL
)

#: How the research agent opens pages, by whether Crawl4AI is connected: a server's tools join only once it is
#: (``connected_mcp_clients``), and an agent is told only of tools it has.
READ_WITH_CRAWL4AI: Final = (" Read web pages with `crawl4ai_md`, and call APIs and open databases with `http_request`, which also opens "
                             "a page when `crawl4ai_md` fails, but not one that its website refuses. Use it only to read.")
READ_WITH_HTTP_REQUEST: Final = (" Open web pages, APIs and open databases with `http_request`, only to read. A page comes back as its raw HTML, so "
                                 "in your program take out the text you need and print only that.")

#: ``research_agent`` for the ElevenLabs agents, which connect to it as an MCP server
#: (elevenlabs.io/docs/eleven-agents/customization/tools/mcp). Mounted at ``/search/mcp``.
search_mcp = FastMCP("oubli-search")

RESEARCH_AGENT = "research_agent"

#: What both ``research_agent`` tools tell the model.
RESEARCH_DESCRIPTION = """A research agent that searches the web, reads the pages and answers with its
sources' links. Its agent_type is the search effort, from fast to max: how much you need from it."""

#: The search effort, fast to max. Mistral 5 Nano has no setting for it, so the agent is told.
SEARCH_EFFORTS: dict[str, str] = {
    "fast": "One quick look for a simple fact.",
    "low": "A few sources.",
    "medium": "Several sources, compared.",
    "high": "Many sources, compared and checked.",
    "xhigh": "Every side of the question, its pages read in full.",
    "max": "Everything that can be found.",
}
DEFAULT_EFFORT: Final = "high"


class AnyModelFailure(ModelRetryStrategy):
    """Strands' own waits and tries for any failed model call, not only a throttled one: the retry-strategies page's
    "subclass ``ModelRetryStrategy`` and override ``is_retryable``"
    (https://strandsagents.com/docs/user-guide/sdk/agents/retry-strategies/). The agent tries again with its whole
    conversation. A full context window is the conversation manager's to reduce, and a provider that refused hands over to
    the next one (``next_provider``), a rate limit after these tries. Each agent gets its own instance, as
    the page asks."""

    @override
    def is_retryable(self, exception: Exception) -> bool:
        from agent.api.core.next_provider import refused

        return super().is_retryable(exception) or not (isinstance(exception, ContextWindowOverflowException) or refused(exception))


def _child(spec: AgentSpec) -> Agent:
    """The research agent for one call: the subagent's documented ``builder``, for the Pacific clock
    (``_default_builder``: "a child that needs them requires a custom builder"), its tools and its search effort.
    Strands' ``http_request`` always opens web pages, whichever tool servers are connected (Tim, 2026-12-25), on an
    ``httpx`` client that follows a website's redirects, as its docs show; its ``programmatic_tool_caller`` lets the agent
    run every look-up in one step. What it finds stays whole, as reading it back would be a request more, unless it alone
    is more than the conversation may hold (``panel_agent.context_manager``)."""
    from strands.context_manager import Offload
    from strands.vended_tools import make_http_request
    from strands_harness.tools.programmatic_tool_caller import make_programmatic_tool_caller

    from agent.api.core.next_provider import routed
    from agent.api.core.panel_agent import build_model, compression_threshold, context_manager
    from agent.api.core.provider_clients import connected_mcp_clients

    level = spec.agent_type or DEFAULT_EFFORT
    model = routed(build_model(app_config.RON_SEARCH_PROVIDER, app_config.RON_SEARCH_AGENT_MODEL), app_config.RON_SEARCH_PROVIDER)
    results = Offload.truncate("tool_results").when(block_threshold=f"{compression_threshold(model):%}")
    child = Agent(model=model, name=spec.name,
                  context_manager=context_manager(model, results),
                  tools=[*connected_mcp_clients(hosted_web_clients(wait=False)),
                         make_http_request(client=httpx.AsyncClient(follow_redirects=True)), make_programmatic_tool_caller()],
                  plugins=ensure_pacific_clock(), retry_strategy=AnyModelFailure(), callback_handler=None, load_tools_from_directory=False)
    reading = READ_WITH_CRAWL4AI if f"{CRAWL4AI_PREFIX}_md" in child.tool_names else READ_WITH_HTTP_REQUEST
    ranking = QUICKWIT_PROMPT if f"{QUICKWIT_PREFIX}_search" in child.tool_names else ""
    child.system_prompt = f"{SEARCH_PROMPT}{reading}{ranking}\n\nSearch effort: {level}. {SEARCH_EFFORTS[level]}"
    return child


@cache
def research_agent() -> AgentTool:
    """Strands' ``subagent``, named ``research_agent``: each call streams the child's events, so its progress reaches
    the screen, and every agent runs it in the background (Strands' ``always`` policy, ``search_in_background``)."""
    return make_subagent(builder=_child, presets={level: Preset(description=words) for level, words in SEARCH_EFFORTS.items()},
                         default_preset=DEFAULT_EFFORT, instructions=Fixed(SEARCH_PROMPT),
                         tools=Fixed([]), name=RESEARCH_AGENT, description=RESEARCH_DESCRIPTION)


@search_mcp.tool(name=RESEARCH_AGENT, description=RESEARCH_DESCRIPTION)
async def research_for_mcp(task: str, agent_type: Literal["fast", "low", "medium", "high", "xhigh", "max"] = DEFAULT_EFFORT) -> str:
    """``research_agent`` for the ElevenLabs agents' MCP connection, which takes the answer whole: the same child, built
    the same way.

    Args:
        task: What to find out, in full: the question, and any place, date or site it depends on.
        agent_type: The search effort, from fast to max: how much you need from it.
    """
    child = _child(AgentSpec(name=RESEARCH_AGENT, agent_type=agent_type, instructions=SEARCH_PROMPT, tools=[]))
    return str(await child.invoke_async(task))


def search_in_background(policy: Any) -> Any:
    """An agent's ``background_tasks`` with ``research_agent`` always in the background, Strands' ``always`` policy
    (strandsagents.com, tools, background tasks: "Matching tools run in the background"). ``False`` stays off; with no
    ``agentic`` list the SDK lets the model choose for every other tool."""
    if policy is False:
        return False
    resolved = dict(policy) if isinstance(policy, dict) else {}
    resolved["always"] = list(dict.fromkeys([*resolved.get("always", []), RESEARCH_AGENT]))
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
    """``research_agent``, where its model's provider has its key."""
    from agent.api.core.panel_agent import provider_api_key

    return [research_agent()] if provider_api_key(app_config.RON_SEARCH_PROVIDER) else []


def close_pooled_web_clients() -> None:
    """Release the lifespan consumer on hosted web ``MCPClient``s during server shutdown."""
    from agent.api.core.provider_clients import evict_mcp_clients

    evict_mcp_clients(lambda key: bool(key) and key[0] in ("firecrawl", "quickwit", "semantic_scholar", "deepgram", "crawl4ai"))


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


def crawl4ai_clients(*, wait: bool = True) -> list[MCPClient]:
    """Crawl4AI's own MCP server as a lifespan-owned ``MCPClient``; none without ``RON_CRAWL4AI_URL``. Agents get its page
    reader, ``md``: its other tools return whole raw pages, files kept on its server, or Crawl4AI's own manual. It speaks
    SSE, which ``auto_reconnect`` doesn't cover, so the pool's ``refresh`` brings a new connection."""
    from mcp.client.sse import sse_client

    from agent.api.core.provider_clients import get_mcp_client

    url, token = app_config.CRAWL4AI_URL, app_config.CRAWL4AI_API_TOKEN
    if not url:
        return []
    return [get_mcp_client(
        ("crawl4ai", url, token),
        lambda: MCPClient(lambda: sse_client(f"{url}/mcp/sse", headers={"Authorization": f"Bearer {token}"}),
                          prefix=CRAWL4AI_PREFIX, tool_filters={"allowed": ["md"]}, continue_on_error=True),
        wait=wait, refresh=True,
    )]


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
    """Crawl4AI (``crawl4ai_clients``), Quickwit, Semantic Scholar, Firecrawl and Deepgram (``deepgram_client``) as lifespan-owned ``MCPClient``s.

    Uses Strands' native ``auto_reconnect=True``, ``continue_on_error=True``, and ``ToolProvider``
    consumer ref-counting so every agent reuses the already-initialized remote MCP sessions and
    cached tool lists instead of repeating remote ``initialize`` + ``tools/list`` handshakes.
    """
    from agent.api.core.provider_clients import get_mcp_client

    clients: list[MCPClient] = crawl4ai_clients(wait=wait)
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
