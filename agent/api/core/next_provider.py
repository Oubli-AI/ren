"""Which provider goes on when one refuses a request (Tim, 2026-12-27): the next one from A to Z that has an API key, and
back to A after Z. Each provider gets one turn per run; once all of them have refused, the run ends and says why.

Two ways in, one rule:

- An agent the runtime restarts on its Strands session (a chat, a task run, the tool fixer) is restarted on
  ``next_selection``. Strands' own ``ModelRouter`` is not used there: with it "``agent.model`` stays the first declared
  candidate", so summaries, memory and the context window would stay with the provider that refused
  (https://strandsagents.com/docs/user-guide/concepts/model-providers/model-routing/).
- An agent that runs once (the research agent, Squad's agents, a specialist) takes ``routed``: Strands' ``ModelRouter``.
"""

from __future__ import annotations

import logging
from collections.abc import Collection, Mapping
from typing import Any

from strands import Agent
from strands.models import ModelRouter
from strands.models.routing import FallbackStrategy, RoutingCandidate, RoutingContext
from strands.types.exceptions import ModelThrottledException

logger = logging.getLogger(__name__)

#: The chat's own names for the providers (``ModelSelector.tsx``); A to Z goes by these.
LABELS: dict[str, str] = {
    "anthropic": "Anthropic", "deepseek": "DeepSeek", "gemini": "Gemini", "mistral": "Mistral", "nim": "NVIDIA NIM",
    "openai": "OpenAI", "telnyx": "Telnyx", "xai": "xAI",
}


def _refusal(error: BaseException | None) -> BaseException | None:
    """The provider's own refusal on ``error``'s cause chain: an HTTP 4xx answer (no credit, a bad key, a rate limit,
    a model or request it won't take), or xAI's gRPC equivalent. A timeout (408), a server error (5xx) and a lost
    connection are failures, not refusals."""
    import anthropic
    import grpc
    import grpc.aio
    import openai
    from google.genai import errors as gemini

    seen: set[int] = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        if isinstance(error, (openai.APIStatusError, anthropic.APIStatusError)):
            return error if 400 <= error.status_code < 500 and error.status_code != 408 else None
        if isinstance(error, gemini.APIError):
            return error if 400 <= error.code < 500 and error.code != 408 else None
        if isinstance(error, (grpc.Call, grpc.aio.AioRpcError)):
            return error if error.code() in (
                grpc.StatusCode.UNAUTHENTICATED, grpc.StatusCode.PERMISSION_DENIED, grpc.StatusCode.RESOURCE_EXHAUSTED,
                grpc.StatusCode.INVALID_ARGUMENT, grpc.StatusCode.FAILED_PRECONDITION, grpc.StatusCode.NOT_FOUND,
            ) else None
        if isinstance(error, ModelThrottledException) and error.__cause__ is None:
            return error
        error = error.__cause__
    return None


def refused(error: BaseException | None) -> bool:
    """True when the provider answered and refused the request."""
    return _refusal(error) is not None


def reason(error: BaseException) -> str:
    """The provider's own words."""
    refusal: Any = _refusal(error) or error
    words = refusal.details() if callable(getattr(refusal, "details", None)) else getattr(refusal, "message", None)
    return str(words or refusal)


def providers_from(provider: str | None) -> list[str]:
    """Every provider with an API key that chats may use, A to Z, from the one after ``provider`` round to the one before it."""
    from agent.api.core.panel_agent import configured_providers

    ready = sorted((name for name in configured_providers() if name != provider), key=lambda name: LABELS[name].lower())
    after = LABELS.get(provider or "", "").lower()
    return [name for name in ready if LABELS[name].lower() > after] + [name for name in ready if LABELS[name].lower() < after]


def next_selection(provider: str, refusals: Collection[str]) -> dict[str, Any] | None:
    """The provider that goes on, on its own default model, or ``None`` when every one has refused. A reasoning level belongs to one
    provider's model, so the next one thinks at its own default."""
    from agent.api.core.panel_agent import provider_default_model

    for name in providers_from(provider):
        if name not in refusals:
            return {"provider": name, "model_id": provider_default_model(name), "reasoning_effort": None}  # type: ignore[arg-type]
    return None


def drop_private_state(agent: Agent) -> None:
    """Take Grok's encrypted copy of the conversation out of a fresh agent's history when another provider goes on.

    Strands keeps each provider's private reasoning from the others by its ``providerData`` tag (``_model_proxy.py``,
    ``_without_foreign_reasoning``); ``strands_xai`` stores its copy untagged. Gemini and Claude can't read it, and Grok,
    asked again later, would go by that old copy and miss everything the others said. The conversation itself stays whole.
    """
    for index, message in enumerate(agent.messages):
        kept = [block for block in message["content"]
                if not ("redactedContent" in block.get("reasoningContent", {}) and "providerData" not in block["reasoningContent"])]
        if len(kept) != len(message["content"]):
            agent.messages[index] = {**message, "content": kept or [{"text": "[blank text]"}]}


class EveryProviderRefused(RuntimeError):
    """No provider with an API key took the request."""

    def __init__(self, refusals: Mapping[str, str]) -> None:
        said = "\n".join(f"{LABELS.get(name, name)}: {words}" for name, words in refusals.items())
        super().__init__(f"Every provider with an API key refused this request, so Oubli stopped.\n{said}")


class NextOnRefusal(FallbackStrategy):
    """Strands' ordered fallback, for a refusal only; any other failure is left as it was ("Custom ``RoutingStrategy``", same page)."""

    async def select(self, context: RoutingContext, **kwargs: Any) -> RoutingCandidate | None:
        if context.attempts and context.attempts[-1].exception is not None and not refused(context.attempts[-1].exception):
            return None
        return await super().select(context, **kwargs)


def routed(model: Any, provider: str | None, **options: Any) -> ModelRouter:
    """``model``, then every other provider with a key, A to Z, on its own default model: Strands' ``ModelRouter``.
    ``options`` are ``build_model``'s."""
    from agent.api.core.panel_agent import build_model, provider_default_model

    candidates = [RoutingCandidate(model, name=provider)]
    for name in providers_from(provider):
        try:
            candidates.append(RoutingCandidate(build_model(name, provider_default_model(name), **options), name=name))  # type: ignore[arg-type]
        except Exception as error:  # a provider that can't be set up must not cost the agent its own
            logger.warning("provider=<%s>, error=<%s> | left out of the providers that can go on", name, error)
    return ModelRouter(candidates, strategy=NextOnRefusal())
