"""Lifespan-owned native SDK client pool for all model providers, Supabase, and outbound HTTP.

Every provider keeps its official SDK and reuses long-lived pooled HTTP/2 or gRPC connections
across turns instead of opening and tearing down a fresh client on every ``stream()`` call:

- OpenAI, Telnyx, NVIDIA NIM: ``openai.AsyncOpenAI(max_retries=0)`` (owns its own connection pool)
- Anthropic: ``anthropic.AsyncAnthropic(max_retries=0)`` (owns its internal ``httpx2`` pool)
- Google Gemini: ``google.genai.Client()`` (uses its native pooled ``aiohttp`` / ``AsyncHttpxClient``)
- xAI: ``xai_sdk.AsyncClient()`` (gRPC channel initialized on the event loop; ``XAI_SDK_DISABLE_TRACING=1``)
- Mistral: ``client_args={"async_client": ..., "retry_config": ...}`` (plain lifespan-owned ``httpx.AsyncClient(follow_redirects=True)`` so ``Mistral.__aexit__`` keeps the pool warm across turns while Mistral keeps its own per-request ``timeout_ms``)

No model timeout is set here: every model SDK keeps its own default timeout. The shared web
connection (web search, Supabase, page fetches) has no time limit, as each of those calls had before.

Retries belong exclusively to Strands' ``ModelRetryStrategy`` (``max_retries=0`` / ``strategy="none"``
on the HTTP clients) so transient failures are never double-retried.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import os
import threading
from collections.abc import Callable
from typing import Any
from weakref import WeakKeyDictionary

import httpx

logger = logging.getLogger(__name__)

_lock = threading.RLock()
_main_loop: asyncio.AbstractEventLoop | None = None
_main_http: httpx.AsyncClient | None = None
_main_ssrf_http: httpx.AsyncClient | None = None
_main_mistral_http: httpx.AsyncClient | None = None
_main_clients: dict[tuple[Any, ...], Any] = {}
_main_supabase: dict[tuple[Any, ...], Any] = {}
_warm_task: asyncio.Task[Any] | None = None

# Per-event-loop fallback for standalone asyncio.run() callers (e.g., unit tests outside FastAPI lifespan).
_loop_http: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = WeakKeyDictionary()
_loop_ssrf_http: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = WeakKeyDictionary()
_loop_mistral_http: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = WeakKeyDictionary()
_loop_clients: WeakKeyDictionary[asyncio.AbstractEventLoop, dict[tuple[Any, ...], Any]] = WeakKeyDictionary()
_loop_supabase: WeakKeyDictionary[asyncio.AbstractEventLoop, dict[tuple[Any, ...], Any]] = WeakKeyDictionary()

# Lifespan-owned MCPClients kept warm through Strands' public ToolProvider add_consumer/remove_consumer API.
LIFESPAN_MCP_CONSUMER = "ron-lifespan"
_mcp_lock = threading.Lock()
_mcp_clients: dict[tuple[Any, ...], Any] = {}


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


def _active_scope() -> tuple[httpx.AsyncClient, dict[tuple[Any, ...], Any], asyncio.AbstractEventLoop | None]:
    """Return ``(http_client, sdk_cache, loop)`` for the active FastAPI lifespan or current loop."""
    with _lock:
        loop = _running_loop()
        if _main_http is not None and not _main_http.is_closed and (loop is None or loop is _main_loop):
            return _main_http, _main_clients, _main_loop
        if loop is not None:
            http = _loop_http.get(loop)
            if http is None or http.is_closed:
                http = _make_http_client()
                _loop_http[loop] = http
            cache = _loop_clients.setdefault(loop, {})
            return http, cache, loop
        # Synchronous caller outside lifespan and outside an event loop (e.g. offline unit test).
        return _make_http_client(), {}, None


def active_http_client() -> httpx.AsyncClient | None:
    """Return the lifespan HTTP/2 client if initialized and open, else ``None``."""
    with _lock:
        if _main_http is not None and not _main_http.is_closed:
            return _main_http
        return None


def shared_http_client() -> httpx.AsyncClient:
    """Return the pooled HTTP/2 ``httpx.AsyncClient`` for the active FastAPI lifespan or current loop."""
    http, _, _ = _active_scope()
    return http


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


def get_mcp_client(key: tuple[Any, ...], factory: Callable[[], Any]) -> Any:
    """Return a lifespan-owned Strands ``MCPClient`` kept open via native ``ToolProvider.add_consumer``.

    Agents attach directly via ``Agent(tools=[..., client])`` so Strands manages per-agent consumer
    ref-counting and caches the tool list inside ``MCPClient`` natively. If a previous ``continue_on_error``
    startup failed (public ``client.connection_failed`` property), the entry is replaced so outages recover.
    """
    with _mcp_lock:
        client = _mcp_clients.get(key)
        if client is not None and not client.connection_failed:
            client.add_consumer(LIFESPAN_MCP_CONSUMER)
            return client
        if client is not None:
            try:
                client.remove_consumer(LIFESPAN_MCP_CONSUMER)
            except Exception:
                pass
        client = factory()
        client.add_consumer(LIFESPAN_MCP_CONSUMER)
        _mcp_clients[key] = client
        return client


def is_lifespan_mcp_client(client: Any) -> bool:
    """True when ``client`` is owned by the process lifespan MCP pool."""
    with _mcp_lock:
        return any(existing is client for existing in _mcp_clients.values())


def evict_mcp_clients(predicate: Callable[[tuple[Any, ...]], bool]) -> None:
    """Release the lifespan consumer on pooled ``MCPClient`` entries matching ``predicate``."""
    with _mcp_lock:
        keys = [key for key in _mcp_clients if predicate(key)]
        clients = [_mcp_clients.pop(key) for key in keys]
    for client in clients:
        try:
            client.remove_consumer(LIFESPAN_MCP_CONSUMER)
        except Exception:
            logger.debug("MCP client consumer release failed", exc_info=True)


def close_mcp_clients() -> None:
    """Release the lifespan consumer on every pooled ``MCPClient`` during server shutdown."""
    evict_mcp_clients(lambda _key: True)


def get_openai_client(
    *,
    api_key: str,
    base_url: str | None = None,
    max_retries: int | None = None,
) -> Any:
    """Return a pooled ``openai.AsyncOpenAI`` on its own connection pool and the SDK's default timeout."""
    import openai

    retries = 0 if max_retries is None else max_retries
    _, cache, loop = _active_scope()
    key = ("openai", api_key, base_url or "", retries, id(openai.AsyncOpenAI))
    with _lock:
        client = cache.get(key)
        if client is not None:
            return client
        kwargs: dict[str, Any] = {
            "api_key": api_key,
            "max_retries": retries,
        }
        if base_url:
            kwargs["base_url"] = base_url
        client = openai.AsyncOpenAI(**kwargs)
        if loop is not None:
            cache[key] = client
        return client


def get_anthropic_client(
    *,
    api_key: str,
    max_retries: int | None = None,
) -> Any:
    """Return a pooled ``anthropic.AsyncAnthropic`` (reuses its native ``httpx2`` connection pool)."""
    import anthropic

    retries = 0 if max_retries is None else max_retries
    _, cache, loop = _active_scope()
    key = ("anthropic", api_key, retries, id(anthropic.AsyncAnthropic))
    with _lock:
        client = cache.get(key)
        if client is not None:
            return client
        client = anthropic.AsyncAnthropic(
            api_key=api_key,
            max_retries=retries,
        )
        if loop is not None:
            cache[key] = client
        return client


def get_gemini_client(*, api_key: str) -> Any:
    """Return a pooled ``google.genai.Client`` using the SDK's own native transport and defaults."""
    from google import genai

    _, cache, loop = _active_scope()
    key = ("gemini", api_key, id(genai.Client))
    with _lock:
        client = cache.get(key)
        if client is not None:
            return client
        client = genai.Client(api_key=api_key)
        if loop is not None:
            cache[key] = client
        return client


def get_xai_client(*, api_key: str) -> Any | None:
    """Return a pooled ``xai_sdk.AsyncClient`` if an event loop is available, else ``None``.

    ``grpc.aio.secure_channel`` requires a running event loop at construction time. In FastAPI
    production ``init_provider_clients()`` pre-creates the shared ``AsyncClient`` on the main
    event loop so worker threads (``asyncio.to_thread``) reuse it safely. Offline synchronous
    callers without a loop fall back cleanly to ``client_args``.
    """
    os.environ.setdefault("XAI_SDK_DISABLE_TRACING", "1")
    import xai_sdk

    _, cache, loop = _active_scope()
    key = ("xai", api_key, id(xai_sdk.AsyncClient))
    with _lock:
        client = cache.get(key)
        if client is not None:
            return client
        current = _running_loop()
        if current is None:
            return None
        client = xai_sdk.AsyncClient(api_key=api_key)
        if loop is current:
            cache[key] = client
        return client


def _mistral_http_client() -> httpx.AsyncClient:
    """Lifespan-owned plain ``httpx.AsyncClient(http2=True, follow_redirects=True)`` for Mistral pooling."""
    global _main_mistral_http
    with _lock:
        loop = _running_loop()
        if _main_loop is not None and (loop is None or loop is _main_loop):
            if _main_mistral_http is None or _main_mistral_http.is_closed:
                _main_mistral_http = httpx.AsyncClient(http2=True, follow_redirects=True)
            return _main_mistral_http
        if loop is not None:
            http = _loop_mistral_http.get(loop)
            if http is None or http.is_closed:
                http = httpx.AsyncClient(http2=True, follow_redirects=True)
                _loop_mistral_http[loop] = http
            return http
        return httpx.AsyncClient(http2=True, follow_redirects=True)


def get_mistral_client_args(*, api_key: str) -> dict[str, Any]:
    """Return ``MistralModel(client_args=...)`` reusing a warm ``httpx.AsyncClient`` across turns."""
    from mistralai.client.utils.retries import BackoffStrategy, RetryConfig

    return {
        "api_key": api_key,
        "async_client": _mistral_http_client(),
        "retry_config": RetryConfig(
            strategy="none",
            backoff=BackoffStrategy(1, 1, 1.0, 1),
            retry_connection_errors=False,
        ),
    }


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
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required on the Ren API host.")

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
    """Initialize the process-wide HTTP/2 pool and event-loop-bound gRPC clients at FastAPI startup."""
    global _main_loop, _main_http, _warm_task

    os.environ.setdefault("XAI_SDK_DISABLE_TRACING", "1")
    loop = asyncio.get_running_loop()
    with _lock:
        _main_loop = loop
        if _main_http is None or _main_http.is_closed:
            _main_http = _make_http_client()

    # Pre-create xAI's gRPC AsyncClient on the main event loop so worker-thread build_model() reuses it.
    from agent.api.core import config as app_config

    xai_key = os.getenv("XAI_API_KEY") or app_config.XAI_API_KEY
    if xai_key:
        try:
            get_xai_client(api_key=xai_key)
        except Exception:
            logger.debug("xAI gRPC AsyncClient pre-warm skipped", exc_info=True)

    # Warm dynamic /models metadata catalogues asynchronously (never blocks startup or chat hot path).
    if _warm_task is None or _warm_task.done():
        _warm_task = loop.create_task(_warm_provider_metadata(), name="provider-metadata-warmup")


async def close_all_clients() -> None:
    """Close all lifespan-owned SDK clients and HTTP pools cleanly on shutdown."""
    global _main_loop, _main_http, _main_ssrf_http, _main_mistral_http, _warm_task

    warm = _warm_task
    _warm_task = None
    if warm is not None and not warm.done():
        warm.cancel()
        try:
            await warm
        except BaseException:
            pass

    with _lock:
        clients = list(_main_clients.values())
        _main_clients.clear()
        _main_supabase.clear()
        http = _main_http
        _main_http = None
        ssrf_http = _main_ssrf_http
        _main_ssrf_http = None
        mistral_http = _main_mistral_http
        _main_mistral_http = None
        _main_loop = None

    for client in clients:
        try:
            aio = getattr(client, "aio", None)
            if aio is not None and hasattr(aio, "aclose") and inspect.iscoroutinefunction(aio.aclose):
                await aio.aclose()
            elif hasattr(client, "close") and inspect.iscoroutinefunction(client.close):
                # Skip clients sharing _main_http so we only close _main_http once below.
                if getattr(client, "_client", None) is http:
                    continue
                await client.close()
        except Exception:
            logger.debug("Provider client close failed", exc_info=True)

    for pool in (http, ssrf_http, mistral_http):
        if pool is not None and not pool.is_closed:
            try:
                await pool.aclose()
            except Exception:
                logger.debug("Shared httpx client close failed", exc_info=True)
