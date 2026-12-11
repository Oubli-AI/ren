"""Lifespan-owned native SDK client pool for all model providers, Supabase, and outbound HTTP.

Every provider keeps its official SDK and reuses long-lived pooled HTTP/2 or gRPC connections
across turns instead of opening and tearing down a fresh client on every ``stream()`` call:

- OpenAI, Perplexity, Telnyx, NVIDIA NIM: ``openai.AsyncOpenAI(http_client=shared_http, max_retries=0)``
- Anthropic: ``anthropic.AsyncAnthropic(max_retries=0)`` (owns its internal ``httpx2`` pool)
- Google Gemini: ``google.genai.Client(http_options=HttpOptions(httpx_async_client=shared_http, timeout=120_000))``
- xAI: ``xai_sdk.AsyncClient(timeout=120.0)`` (gRPC channel initialized on the event loop; ``XAI_SDK_DISABLE_TRACING=1``)
- Mistral: ``client_args={"async_client": shared_http, "timeout_ms": 120_000, "retry_config": ...}``
  (``mistralai.Mistral.__aexit__`` preserves caller-supplied ``async_client`` without closing it)

Retries belong exclusively to Strands' ``ModelRetryStrategy`` (``max_retries=0`` / ``strategy="none"``
on the HTTP clients) so transient failures are never double-retried.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import os
import threading
from typing import Any
from weakref import WeakKeyDictionary

import httpx

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 120.0
DEFAULT_TIMEOUT_MS = int(DEFAULT_TIMEOUT_SECONDS * 1000)

DEFAULT_HTTP_LIMITS = httpx.Limits(
    max_connections=200,
    max_keepalive_connections=50,
    keepalive_expiry=60.0,
)
DEFAULT_HTTP_TIMEOUT = httpx.Timeout(
    connect=10.0,
    read=DEFAULT_TIMEOUT_SECONDS,
    write=30.0,
    pool=10.0,
)

_lock = threading.RLock()
_main_loop: asyncio.AbstractEventLoop | None = None
_main_http: httpx.AsyncClient | None = None
_main_clients: dict[tuple[Any, ...], Any] = {}
_main_supabase: dict[tuple[str, str], Any] = {}
_warm_task: asyncio.Task[Any] | None = None

# Per-event-loop fallback for standalone asyncio.run() callers (e.g., unit tests outside FastAPI lifespan).
_loop_http: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = WeakKeyDictionary()
_loop_clients: WeakKeyDictionary[asyncio.AbstractEventLoop, dict[tuple[Any, ...], Any]] = WeakKeyDictionary()
_loop_supabase: WeakKeyDictionary[asyncio.AbstractEventLoop, dict[tuple[str, str], Any]] = WeakKeyDictionary()


def _make_http_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        http2=True,
        limits=DEFAULT_HTTP_LIMITS,
        timeout=DEFAULT_HTTP_TIMEOUT,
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


def shared_http_client() -> httpx.AsyncClient:
    """Return the pooled HTTP/2 ``httpx.AsyncClient`` for the active FastAPI lifespan or current loop."""
    http, _, _ = _active_scope()
    return http


def get_openai_client(
    *,
    api_key: str,
    base_url: str | None = None,
    max_retries: int | None = None,
) -> Any:
    """Return a pooled ``openai.AsyncOpenAI`` backed by :func:`shared_http_client`."""
    import openai

    retries = 0 if max_retries is None else max_retries
    http, cache, loop = _active_scope()
    key = ("openai", api_key, base_url or "", retries, id(openai.AsyncOpenAI))
    with _lock:
        client = cache.get(key)
        if client is not None:
            return client
        kwargs: dict[str, Any] = {
            "api_key": api_key,
            "http_client": http,
            "max_retries": retries,
            "timeout": DEFAULT_HTTP_TIMEOUT,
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
            timeout=DEFAULT_TIMEOUT_SECONDS,
        )
        if loop is not None:
            cache[key] = client
        return client


def get_gemini_client(*, api_key: str) -> Any:
    """Return a pooled ``google.genai.Client`` backed by :func:`shared_http_client`."""
    from google import genai

    http, cache, loop = _active_scope()
    key = ("gemini", api_key, id(genai.Client))
    with _lock:
        client = cache.get(key)
        if client is not None:
            return client
        client = genai.Client(
            api_key=api_key,
            http_options=genai.types.HttpOptions(
                httpx_async_client=http,
                timeout=DEFAULT_TIMEOUT_MS,
            ),
        )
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
        client = xai_sdk.AsyncClient(api_key=api_key, timeout=DEFAULT_TIMEOUT_SECONDS)
        if loop is current:
            cache[key] = client
        return client


def get_mistral_client_args(*, api_key: str) -> dict[str, Any]:
    """Return ``MistralModel(client_args=...)`` wired to the shared ``httpx.AsyncClient``."""
    from mistralai.client.utils.retries import BackoffStrategy, RetryConfig

    return {
        "api_key": api_key,
        "async_client": shared_http_client(),
        "timeout_ms": DEFAULT_TIMEOUT_MS,
        "retry_config": RetryConfig(
            strategy="none",
            backoff=BackoffStrategy(1, 1, 1.0, 1),
            retry_connection_errors=False,
        ),
    }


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
    global _main_loop, _main_http, _warm_task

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
        _main_loop = None

    for client in clients:
        try:
            if hasattr(client, "close") and inspect.iscoroutinefunction(client.close):
                # Skip clients sharing _main_http so we only close _main_http once below.
                if getattr(client, "_client", None) is http:
                    continue
                await client.close()
        except Exception:
            logger.debug("Provider client close failed", exc_info=True)

    if http is not None and not http.is_closed:
        try:
            await http.aclose()
        except Exception:
            logger.debug("Shared httpx client close failed", exc_info=True)
