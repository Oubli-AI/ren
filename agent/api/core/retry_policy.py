"""Shared retry classification, backoff, run-budget hook, and ephemeral context middleware plugin."""

from __future__ import annotations

import inspect
import logging
import math
import random
import time
from collections.abc import Callable, Iterator
from typing import Any

import grpc
import grpc.aio
import httpx
from pydantic import ValidationError
from strands import ModelRetryStrategy
from strands.hooks import HookProvider, HookRegistry
from strands.hooks.events import BeforeModelCallEvent
from strands.middleware.stages import InvokeModelContext, InvokeModelStage
from strands.plugins import Plugin
from strands.types.exceptions import (
    CheckpointException,
    ConcurrencyException,
    EventLoopException,
    ModelThrottledException,
    SnapshotException,
    StructuredOutputException,
)

logger = logging.getLogger(__name__)

_TRANSIENT_HTTP_STATUS = frozenset({408, 429, 500, 502, 503, 504, 529})
_DETERMINISTIC_HTTP_STATUS = frozenset({400, 401, 403, 404, 405, 422})


def _iter_exception_chain(exc: BaseException) -> Iterator[BaseException]:
    """Yield ``exc`` and every wrapped ``original_exception``, ``__cause__``, and ``__context__`` without cycles."""
    stack: list[BaseException] = [exc]
    visited: set[int] = set()
    while stack:
        current = stack.pop()
        obj_id = id(current)
        if obj_id in visited:
            continue
        visited.add(obj_id)
        yield current
        if isinstance(current, EventLoopException) and isinstance(current.original_exception, BaseException):
            stack.append(current.original_exception)
        if current.__cause__ is not None:
            stack.append(current.__cause__)
        if current.__context__ is not None:
            stack.append(current.__context__)


def unwrap_exception(exc: BaseException) -> BaseException:
    """Return the deepest unwrapped root cause across ``EventLoopException.original_exception``, ``__cause__``, and ``__context__``."""
    current: BaseException = exc
    visited: set[int] = {id(current)}
    while True:
        nxt: BaseException | None = None
        if isinstance(current, EventLoopException) and isinstance(current.original_exception, BaseException):
            nxt = current.original_exception
        elif current.__cause__ is not None:
            nxt = current.__cause__
        elif current.__context__ is not None:
            nxt = current.__context__
        if nxt is None or id(nxt) in visited:
            return current
        visited.add(id(nxt))
        current = nxt


def _extract_http_status(exc: BaseException) -> int | None:
    """Read an HTTP status code from httpx or provider SDK exception objects."""
    if isinstance(exc, httpx.HTTPStatusError) and exc.response is not None:
        return exc.response.status_code
    for attr in ("status_code", "http_status", "code"):
        value = getattr(exc, attr, None)
        if isinstance(value, int) and 100 <= value <= 599:
            return value
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None)
    if isinstance(status, int) and 100 <= status <= 599:
        return status
    return None


def _timeout_types() -> tuple[type[BaseException], ...]:
    types: list[type[BaseException]] = [TimeoutError, httpx.TimeoutException]
    try:
        import openai

        types.append(openai.APITimeoutError)
    except Exception:
        pass
    try:
        import anthropic

        types.append(anthropic.APITimeoutError)
    except Exception:
        pass
    return tuple(types)


def _transient_sdk_types() -> tuple[type[BaseException], ...]:
    types: list[type[BaseException]] = [
        ModelThrottledException,
        httpx.TransportError,
        httpx.RemoteProtocolError,
        httpx.ReadError,
    ]
    try:
        import openai

        types.extend((openai.APIConnectionError, openai.InternalServerError, openai.RateLimitError))
    except Exception:
        pass
    try:
        import anthropic

        types.extend((anthropic.APIConnectionError, anthropic.InternalServerError, anthropic.RateLimitError))
    except Exception:
        pass
    try:
        from google.genai import errors as genai_errors

        types.append(genai_errors.ServerError)
    except Exception:
        pass
    return tuple(types)


def _client_error_types() -> tuple[type[BaseException], ...]:
    types: list[type[BaseException]] = []
    try:
        from google.genai import errors as genai_errors

        types.append(genai_errors.ClientError)
    except Exception:
        pass
    return tuple(types)


def is_model_timeout(exc: BaseException | None) -> bool:
    """True when a provider call timed out anywhere on the exception chain."""
    if exc is None:
        return False
    timeout_cls = _timeout_types()
    for err in _iter_exception_chain(exc):
        if isinstance(err, timeout_cls):
            return True
        if isinstance(err, (grpc.Call, grpc.aio.AioRpcError)) and err.code() == grpc.StatusCode.DEADLINE_EXCEEDED:
            return True
    return False


def is_deterministic_fatal_error(exc: BaseException) -> bool:
    """True for non-retryable client, validation, state, or run-budget failures."""
    client_cls = _client_error_types()
    for err in _iter_exception_chain(exc):
        status = _extract_http_status(err)
        if status in _TRANSIENT_HTTP_STATUS:
            # 408 / 429 are transient even on SDK ClientError subclasses.
            continue
        if status in _DETERMINISTIC_HTTP_STATUS:
            return True
        if client_cls and isinstance(err, client_cls):
            if status is None or status not in _TRANSIENT_HTTP_STATUS:
                return True
        if isinstance(
            err,
            (
                ValueError,
                TypeError,
                KeyError,
                AttributeError,
                ValidationError,
                StructuredOutputException,
                ConcurrencyException,
                SnapshotException,
                CheckpointException,
            ),
        ):
            return True
        if isinstance(err, RuntimeError) and "Run budget exceeded" in str(err):
            return True
    return False


def is_transient_model_error(exc: BaseException) -> bool:
    """True for transient throttling, timeout, transport, or 5xx/408/429 provider errors."""
    if is_deterministic_fatal_error(exc):
        return False
    if is_model_timeout(exc):
        return True
    transient_cls = _transient_sdk_types()
    for err in _iter_exception_chain(exc):
        status = _extract_http_status(err)
        if status in _TRANSIENT_HTTP_STATUS:
            return True
        if isinstance(err, transient_cls):
            return True
        if isinstance(err, (grpc.Call, grpc.aio.AioRpcError)) and err.code() in (
            grpc.StatusCode.UNAVAILABLE,
            grpc.StatusCode.RESOURCE_EXHAUSTED,
        ):
            return True
    return False


def backoff_delay(attempt: int, base: float = 2.0, cap: float = 30.0) -> float:
    """Exponential backoff with bounded jitter: ``min(base * 2^(attempt-1), cap) + U(0, 1)``."""
    return min(base * (2 ** max(0, attempt - 1)), cap) + random.uniform(0.0, 1.0)


class TransientModelRetryStrategy(ModelRetryStrategy):
    """Native Strands retry strategy retrying transient provider, network, and timeout failures only."""

    def __init__(self, *, max_attempts: int = 4, initial_delay: int = 2, max_delay: int = 30) -> None:
        super().__init__(max_attempts=max_attempts, initial_delay=initial_delay, max_delay=max_delay)

    def is_retryable(self, exception: Exception) -> bool:
        return is_transient_model_error(exception)


class RunBudgetHook(HookProvider):
    """Cancels an agent invocation cleanly once its turn or wall-clock budget is exhausted."""

    def __init__(self, *, max_turns: int | None = None, run_timeout: float | None = None) -> None:
        self.max_turns = max_turns
        self.run_timeout = run_timeout
        self.turns = 0
        self.deadline: float | None = (
            time.monotonic() + run_timeout
            if run_timeout is not None and math.isfinite(run_timeout)
            else None
        )

    def register_hooks(self, registry: HookRegistry, **_: Any) -> None:
        registry.add_callback(BeforeModelCallEvent, self._check, order=50)

    def _check(self, event: BeforeModelCallEvent) -> None:
        self.turns += 1
        timeout_exceeded = self.deadline is not None and time.monotonic() >= self.deadline
        turns_exceeded = self.max_turns is not None and self.turns > self.max_turns
        if timeout_exceeded or turns_exceeded:
            timeout_label = f"{self.run_timeout:.0f}s" if self.run_timeout is not None else "unbounded"
            event.cancel = f"Run budget exceeded ({self.turns} turns / {timeout_label})"


class EphemeralContextPlugin(Plugin):
    """Injects ephemeral text into the outgoing model request copy via ``InvokeModelStage.Input`` middleware.

    Never mutates ``agent.messages`` or session snapshots.
    """

    name: str = "ron:ephemeral-context"

    def __init__(
        self,
        render_content: Callable[[InvokeModelContext], Any],
        *,
        name: str = "ron:ephemeral-context",
    ) -> None:
        self.name = name
        self._render_content = render_content
        super().__init__()

    def init_agent(self, agent: Any) -> None:
        agent.add_middleware(InvokeModelStage.Input, self._inject)

    async def _inject(self, context: InvokeModelContext) -> InvokeModelContext:
        try:
            rendered = self._render_content(context)
            if inspect.isawaitable(rendered):
                rendered = await rendered
        except Exception as error:
            logger.warning("plugin=<%s>, reason=<%s> | ephemeral context render failed", self.name, error)
            return context
        if not rendered or not isinstance(rendered, str) or not rendered.strip():
            return context
        if not context.messages:
            return context
        messages = list(context.messages)
        last = messages[-1]
        if last.get("role") != "user":
            return context
        content = list(last.get("content") or [])
        content.append({"text": rendered})
        messages[-1] = {**last, "content": content}
        return context.replace(
            messages=messages,
            dynamic_trailing_blocks=context.dynamic_trailing_blocks + 1,
        )


__all__ = [
    "EphemeralContextPlugin",
    "RunBudgetHook",
    "TransientModelRetryStrategy",
    "backoff_delay",
    "is_deterministic_fatal_error",
    "is_model_timeout",
    "is_transient_model_error",
    "unwrap_exception",
]
