"""Lifespan-owned Supabase clients, MCP clients and outbound HTTP pools.

Model providers are not pooled here: each Strands model is built with ``client_args`` and makes
its own SDK client, as Strands does by default (a client "should not be shared across different
asyncio event loops", strands/models/openai.py and gemini.py).

The shared web connection (web search, Supabase, page fetches) has no time limit, as each of
those calls had before.
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
from collections.abc import Callable, Iterable
from concurrent import futures
from typing import Any
from weakref import WeakKeyDictionary

import httpx

logger = logging.getLogger(__name__)

_lock = threading.RLock()
_main_loop: asyncio.AbstractEventLoop | None = None
_main_http: httpx.AsyncClient | None = None
_main_ssrf_http: httpx.AsyncClient | None = None
_main_supabase: dict[tuple[Any, ...], Any] = {}
_warm_task: asyncio.Task[Any] | None = None

# Per-event-loop fallback for standalone asyncio.run() callers (e.g., unit tests outside FastAPI lifespan).
_loop_http: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = WeakKeyDictionary()
_loop_ssrf_http: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = WeakKeyDictionary()
_loop_supabase: WeakKeyDictionary[asyncio.AbstractEventLoop, dict[tuple[Any, ...], Any]] = WeakKeyDictionary()

# Lifespan-owned MCPClients kept warm through Strands' public ToolProvider add_consumer/remove_consumer API.
LIFESPAN_MCP_CONSUMER = "ron-lifespan"
_mcp_lock = threading.Lock()
_mcp_clients: dict[tuple[Any, ...], Any] = {}
#: Clients connecting in the background to take over from the one in ``_mcp_clients``.
_mcp_replacements: dict[tuple[Any, ...], Any] = {}
#: Each pooled client's first ``load_tools``, which opens its connection.
_mcp_loads: WeakKeyDictionary[Any, futures.Future[Any]] = WeakKeyDictionary()
_mcp_loader = futures.ThreadPoolExecutor(thread_name_prefix="mcp-load")
#: Seconds before the first new try at a server that refused its connection, doubled after each: how Strands' own
#: ``auto_reconnect`` starts (strandsagents.com/docs/user-guide/sdk/tools/mcp-tools/, "Reconnecting Dropped Sessions").
_MCP_RECONNECT_DELAY = 0.5


def _make_http_client(*, follow_redirects: bool = False, trust_env: bool = True) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        http2=True,
        follow_redirects=follow_redirects,
        trust_env=trust_env,
        timeout=None,
    )


def _running_loop() -> asyncio.AbstractEventLoop | None:
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        return None


def _active_http() -> httpx.AsyncClient:
    """Return the HTTP/2 pool for the active FastAPI lifespan or current loop."""
    with _lock:
        loop = _running_loop()
        if _main_http is not None and not _main_http.is_closed and (loop is None or loop is _main_loop):
            return _main_http
        if loop is not None:
            http = _loop_http.get(loop)
            if http is None or http.is_closed:
                http = _make_http_client()
                _loop_http[loop] = http
            return http
        # Synchronous caller outside lifespan and outside an event loop (e.g. offline unit test).
        return _make_http_client()


def active_http_client() -> httpx.AsyncClient | None:
    """Return the lifespan HTTP/2 client if initialized and open, else ``None``."""
    with _lock:
        if _main_http is not None and not _main_http.is_closed:
            return _main_http
        return None


def shared_http_client() -> httpx.AsyncClient:
    """Return the pooled HTTP/2 ``httpx.AsyncClient`` for the active FastAPI lifespan or current loop."""
    return _active_http()


def shared_ssrf_http_client() -> httpx.AsyncClient:
    """Return a pooled HTTP/2 ``httpx.AsyncClient`` with ``follow_redirects=False`` and ``trust_env=False``."""
    global _main_ssrf_http
    with _lock:
        loop = _running_loop()
        if _main_loop is not None and (loop is None or loop is _main_loop):
            if _main_ssrf_http is None or _main_ssrf_http.is_closed:
                _main_ssrf_http = _make_http_client(follow_redirects=False, trust_env=False)
            return _main_ssrf_http
        if loop is not None:
            http = _loop_ssrf_http.get(loop)
            if http is None or http.is_closed:
                http = _make_http_client(follow_redirects=False, trust_env=False)
                _loop_ssrf_http[loop] = http
            return http
        return _make_http_client(follow_redirects=False, trust_env=False)


def _open_mcp_client(key: tuple[Any, ...], factory: Callable[[], Any], delay: float) -> Any:
    """A new pooled client, its connection and tool list loading on a thread of its own."""
    client = factory()
    client.add_consumer(LIFESPAN_MCP_CONSUMER)

    def load() -> Any:
        tools = asyncio.run(client.load_tools())
        if client.connection_failed:
            _ask_again(key, factory, client, delay)
        return tools

    _mcp_loads[client] = _mcp_loader.submit(load)
    return client


def _ask_again(key: tuple[Any, ...], factory: Callable[[], Any], client: Any, delay: float) -> None:
    """After ``delay``, ask again for a server that refused its connection. ``MCPClient`` doesn't: with
    ``continue_on_error`` a failed start "is not retried on subsequent calls" (``MCPClient.load_tools``), and
    ``auto_reconnect`` rebuilds only a session that was open. God's Eye View refuses every first connection after a
    restart: it starts after this server and builds itself for minutes."""
    def ask() -> None:
        with _mcp_lock:
            newest = _mcp_replacements.get(key, _mcp_clients.get(key))
        if newest is client:
            get_mcp_client(key, factory, wait=False, delay=delay * 2)

    timer = threading.Timer(delay, ask)
    timer.daemon = True
    timer.start()


def _release_mcp_client(client: Any) -> None:
    """Let go of a pooled client. Closing it can call this server, so it never runs on the server's event loop."""
    try:
        client.remove_consumer(LIFESPAN_MCP_CONSUMER)
    except Exception:
        logger.debug("MCP client consumer release failed", exc_info=True)


def mcp_client_connected(client: Any) -> bool:
    """True when a pooled client's tools are loaded, so an agent registers them without waiting."""
    load = _mcp_loads.get(client)
    return load is not None and load.done() and load.exception() is None and bool(load.result()) and not client.connection_failed


def get_mcp_client(key: tuple[Any, ...], factory: Callable[[], Any], *, wait: bool = True, refresh: bool = False,
                   delay: float = _MCP_RECONNECT_DELAY) -> Any:
    """Return a lifespan-owned Strands ``MCPClient`` kept open via native ``ToolProvider.add_consumer``.

    Agents attach directly via ``Agent(tools=[..., client])`` so Strands manages per-agent consumer
    ref-counting and caches the tool list inside ``MCPClient`` natively. A client connects off the caller's thread
    as soon as it is asked for (``open_mcp_clients`` asks for all of them at server start). Only its first connection is
    waited for, and never with ``wait=False`` (voice), whose caller leaves out what isn't ``mcp_client_connected``.

    When the connection failed (``client.connection_failed``), or with ``refresh`` (a server whose tools come and go,
    such as the hub's), a replacement connects in the background and takes over once its tools are loaded. A server that
    refuses is tried again by itself, ``delay`` seconds later and then twice as long each time (``_ask_again``).
    """
    released = None
    with _mcp_lock:
        client = _mcp_clients.get(key)
        if client is None:
            client = _mcp_clients[key] = _open_mcp_client(key, factory, delay)
        else:
            replacement = _mcp_replacements.get(key)
            if replacement is not None and _mcp_loads[replacement].done():
                del _mcp_replacements[key]
                if mcp_client_connected(replacement):
                    released, client = client, replacement
                    _mcp_clients[key] = client
                else:
                    released = replacement
            if key not in _mcp_replacements and _mcp_loads[client].done() and (refresh or not mcp_client_connected(client)):
                _mcp_replacements[key] = _open_mcp_client(key, factory, delay)
        load = _mcp_loads[client]
    if released is not None:
        _mcp_loader.submit(_release_mcp_client, released)
    if wait:
        futures.wait([load])
    with _mcp_lock:
        # A failed connection clears the client's consumers; with none, an agent letting go of it would start it again.
        if _mcp_clients.get(key) is client:
            client.add_consumer(LIFESPAN_MCP_CONSUMER)
    return client


def is_lifespan_mcp_client(client: Any) -> bool:
    """True when ``client`` is owned by the process lifespan MCP pool."""
    return client in _mcp_loads


def connected_mcp_clients(clients: Iterable[Any]) -> list[Any]:
    """``clients`` without the pooled ones whose first connection is still under way (or failed): what an agent built
    for a message takes, called with each getter's ``wait=False``, so a message never waits on a tool server. Strands'
    ``MCPClient`` start waits up to its ``startup_timeout`` (30 s by default); such a server joins the agents built after
    it connects."""
    return [client for client in clients if not is_lifespan_mcp_client(client) or mcp_client_connected(client)]


def evict_mcp_clients(predicate: Callable[[tuple[Any, ...]], bool]) -> list[futures.Future[None]]:
    """Release the lifespan consumer on pooled ``MCPClient`` entries matching ``predicate``; the releases under way."""
    with _mcp_lock:
        clients = [pool.pop(key) for pool in (_mcp_clients, _mcp_replacements) for key in list(pool) if predicate(key)]
        for client in clients:
            _mcp_loads.pop(client, None)
    return [_mcp_loader.submit(_release_mcp_client, client) for client in clients]


def open_mcp_clients() -> None:
    """Connect every shared MCP server at once, without waiting, so agents find the tools loaded."""
    from agent.api.core.connections import connection_clients
    from agent.api.core.context_agent import computer_client
    from agent.api.core.config import CONNECTIONS_DIR
    from agent.api.core.mcp_apps import mcp_app_clients
    from agent.api.core.panel_browser import default_browser, live_browser_client
    from agent.api.core.ren_mcp import local_computer_clients, phone_clients, workspace_clients
    from agent.api.core.web_tools import hosted_web_clients

    # The user's window too: a server's default is its own (cloud), and a voice call into the user's window must not be its first connection.
    for browser in {default_browser(), "user"}:
        live_browser_client(browser)
    hosted_web_clients(wait=False)
    mcp_app_clients(wait=False)
    phone_clients(wait=False)
    workspace_clients(wait=False)
    local_computer_clients(wait=False)
    computer_client(wait=False)
    for user in CONNECTIONS_DIR.iterdir() if CONNECTIONS_DIR.is_dir() else ():
        connection_clients(user.name, wait=False)


def close_mcp_clients() -> None:
    """Release the lifespan consumer on every pooled ``MCPClient`` during server shutdown."""
    futures.wait(evict_mcp_clients(lambda _key: True))


async def get_supabase_anon_client(
    *,
    url: str,
    key: str,
    httpx_client: httpx.AsyncClient | None = None,
) -> Any:
    """Return a pooled official async Supabase client (anon/publishable key) for stateless JWT verification."""
    from supabase import AsyncClientOptions, acreate_client

    resolved_url = url.strip().rstrip("/")
    resolved_key = key.strip()
    if httpx_client is not None:
        return await acreate_client(
            resolved_url,
            resolved_key,
            AsyncClientOptions(
                httpx_client=httpx_client,
                auto_refresh_token=False,
                persist_session=False,
            ),
        )

    loop = _running_loop()
    cache_key = ("anon", resolved_url, resolved_key, id(shared_http_client()))
    with _lock:
        store = _main_supabase if (_main_loop is not None and loop is _main_loop) else (
            _loop_supabase.setdefault(loop, {}) if loop is not None else None
        )
        if store is not None and cache_key in store:
            return store[cache_key]

    client = await acreate_client(
        resolved_url,
        resolved_key,
        AsyncClientOptions(
            httpx_client=shared_http_client(),
            auto_refresh_token=False,
            persist_session=False,
        ),
    )
    if store is not None:
        with _lock:
            store.setdefault(cache_key, client)
            return store[cache_key]
    return client


async def get_supabase_service_client(
    *,
    url: str | None = None,
    key: str | None = None,
    httpx_client: httpx.AsyncClient | None = None,
) -> Any:
    """Return a pooled official async Supabase client (service-role key) backed by ``shared_http_client()``."""
    from supabase import AsyncClientOptions, acreate_client

    resolved_url = (url if url is not None else os.getenv("SUPABASE_URL", "")).strip()
    resolved_key = (key if key is not None else os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")).strip()
    if not resolved_url or not resolved_key:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required on the Oubli API host.")

    if httpx_client is not None:
        return await acreate_client(resolved_url, resolved_key, AsyncClientOptions(httpx_client=httpx_client))

    loop = _running_loop()
    cache_key = (resolved_url, resolved_key)
    with _lock:
        store = _main_supabase if (_main_loop is not None and loop is _main_loop) else (
            _loop_supabase.setdefault(loop, {}) if loop is not None else None
        )
        if store is not None and cache_key in store:
            return store[cache_key]

    client = await acreate_client(
        resolved_url,
        resolved_key,
        AsyncClientOptions(httpx_client=shared_http_client()),
    )
    if store is not None:
        with _lock:
            store.setdefault(cache_key, client)
            return store[cache_key]
    return client


async def _warm_provider_metadata() -> None:
    """Populate context-window and media-capability catalogues in the background after startup."""
    from agent.api.core.context_windows import warm_context_windows
    from agent.api.core.media_capabilities import warm_media_capabilities

    await asyncio.gather(
        warm_context_windows(),
        warm_media_capabilities(),
        return_exceptions=True,
    )


async def init_provider_clients() -> None:
    """Initialize the process-wide HTTP/2 pool at FastAPI startup."""
    global _main_loop, _main_http, _warm_task

    loop = asyncio.get_running_loop()
    with _lock:
        _main_loop = loop
        if _main_http is None or _main_http.is_closed:
            _main_http = _make_http_client()

    # Warm dynamic /models metadata catalogues asynchronously (never blocks startup or chat hot path).
    if _warm_task is None or _warm_task.done():
        _warm_task = loop.create_task(_warm_provider_metadata(), name="provider-metadata-warmup")


async def close_all_clients() -> None:
    """Close all lifespan-owned HTTP pools cleanly on shutdown."""
    global _main_loop, _main_http, _main_ssrf_http, _warm_task

    warm = _warm_task
    _warm_task = None
    if warm is not None and not warm.done():
        warm.cancel()
        try:
            await warm
        except BaseException:
            pass

    with _lock:
        _main_supabase.clear()
        http = _main_http
        _main_http = None
        ssrf_http = _main_ssrf_http
        _main_ssrf_http = None
        _main_loop = None

    for pool in (http, ssrf_http):
        if pool is not None and not pool.is_closed:
            try:
                await pool.aclose()
            except Exception:
                logger.debug("Shared httpx client close failed", exc_info=True)
