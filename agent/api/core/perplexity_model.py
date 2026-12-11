"""Perplexity Agent API model provider.

Extends Strands' ``OpenAIResponsesModel`` using the pooled ``openai.AsyncOpenAI`` client
(``self._get_client()``) and single-pass native SSE iteration (``AsyncStream._iter_events()``),
with zero per-turn client creation, zero ``response.aiter_bytes`` monkey-patching, and zero
double JSON decoding.

Verified Agent API wire specifics (https://docs.perplexity.ai/api-reference/agent-post):
- Function-call arguments arrive complete on ``response.output_item.added`` / ``.done``
  (OpenAI-dialect ``response.function_call_arguments.delta`` / ``.done`` are also handled).
- Perplexity-only server-side tool events (``response.reasoning.*``, ``response.skill.loaded``,
  and ``response.output_item.done`` items in ``NATIVE_OUTPUT_ITEM_TYPES``) are yielded directly
  inline as ``{"perplexity": payload}`` StreamEvents in the same single pass.
- Agent-API-only fields (``max_steps``, ``skills``, ``preset``, ``background``,
  ``language_preference``) travel in ``extra_body``, and object tool schemas get ``properties: {}``.
"""

from __future__ import annotations

import inspect
import logging
from collections import Counter
from collections.abc import AsyncGenerator
from types import SimpleNamespace
from typing import Any

import httpx
import openai
from openai.resources.responses import AsyncResponses
from typing_extensions import override

from strands.models._openai_errors import classify_openai_error
from strands.models.openai_responses import (
    OpenAIResponsesModel,
    _CONTEXT_WINDOW_OVERFLOW_MSG,
    _RATE_LIMIT_MSG,
    _OpenAIResponsesStreamError,
    _ToolCallInfo,
)
from strands.types.content import Messages
from strands.types.exceptions import ContextWindowOverflowException, ModelThrottledException
from strands.types.streaming import StreamEvent
from strands.types.tools import ToolChoice, ToolSpec

logger = logging.getLogger(__name__)

#: Perplexity-only ``response.output_item.done`` item types surfaced verbatim to the panel.
NATIVE_OUTPUT_ITEM_TYPES: frozenset[str] = frozenset({
    "search_results", "image_search_results", "people_search_results", "finance_results", "fetch_url_results",
    "sandbox_results", "sandbox_glob", "sandbox_grep", "sandbox_read_file", "sandbox_write_file",
    "sandbox_edit_file", "sandbox_apply_patch", "share_file", "mcp_call", "mcp_list_tools",
    "skill_loaded", "advisor_result",
})

_OPENAI_FIELDS: frozenset[str] = frozenset(inspect.signature(AsyncResponses.create).parameters) - {"self"}


def is_native_event(payload: Any) -> bool:
    """Whether a decoded SSE payload is a Perplexity-only server-side tool event."""
    if not isinstance(payload, dict) or not isinstance(kind := payload.get("type"), str):
        return False
    if kind.startswith("response.reasoning.") or kind == "response.skill.loaded":
        return True
    item = payload.get("item") if kind == "response.output_item.done" else None
    return isinstance(item, dict) and item.get("type") in NATIVE_OUTPUT_ITEM_TYPES


def ensure_object_properties(schema: Any) -> Any:
    """Add ``properties: {}`` to every ``object`` node lacking one (the API 400s otherwise)."""
    if isinstance(schema, dict):
        normalized = {key: ensure_object_properties(value) for key, value in schema.items()}
        if normalized.get("type") == "object" and "properties" not in normalized:
            normalized["properties"] = {}
        return normalized
    if isinstance(schema, list):
        return [ensure_object_properties(item) for item in schema]
    return schema


def _field(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _as_usage(raw: Any) -> Any:
    """Wrap dict usage from raw SSE JSON so ``OpenAIResponsesModel._format_chunk`` reads attributes cleanly."""
    if raw is None or not isinstance(raw, dict):
        return raw
    details = raw.get("input_tokens_details")
    out_details = raw.get("output_tokens_details")
    return SimpleNamespace(
        input_tokens=raw.get("input_tokens", 0),
        output_tokens=raw.get("output_tokens", 0),
        total_tokens=raw.get("total_tokens", 0),
        input_tokens_details=SimpleNamespace(**details) if isinstance(details, dict) else details,
        output_tokens_details=SimpleNamespace(**out_details) if isinstance(out_details, dict) else out_details,
    )


async def _iter_stream_events(response: Any) -> AsyncGenerator[Any, None]:
    """Yield raw dicts once from ``openai.AsyncStream`` (zero double-parse) or objects from mock streams."""
    if isinstance(response, openai.AsyncStream):
        try:
            async for sse in response._iter_events():
                if sse.data.startswith("[DONE]"):
                    break
                try:
                    data = sse.json()
                except ValueError:
                    continue
                if isinstance(data, dict) and data.get("error"):
                    err = data["error"]
                    msg = err.get("message") if isinstance(err, dict) else None
                    raise openai.APIError(
                        message=msg if isinstance(msg, str) and msg else "An error occurred during streaming",
                        request=response.response.request,
                        body=err,
                    )
                yield data
        finally:
            await response.response.aclose()
        return

    async for event in response:
        yield event


class PerplexityResponsesModel(OpenAIResponsesModel):
    """Pooled ``OpenAIResponsesModel`` with single-pass Perplexity native-tool events and argument capture."""

    @classmethod
    @override
    def _format_request_messages(
        cls,
        messages: Messages,
        *,
        skipped_blocks: Counter[str] | None = None,
        reasoning_model_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Ensure ``function_call_output`` items precede any user text on the same tool-result turn."""
        formatted: list[dict[str, Any]] = []
        for message in messages:
            items = super()._format_request_messages(
                [message], skipped_blocks=skipped_blocks, reasoning_model_id=reasoning_model_id
            )
            if message["role"] == "user" and any("toolResult" in block for block in message["content"]):
                items.sort(key=lambda item: item.get("type") != "function_call_output")
            formatted.extend(items)
        return formatted

    @override
    def _format_request(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        request = super()._format_request(*args, **kwargs)
        request["tools"] = [
            ensure_object_properties(tool) if tool.get("type") == "function" else tool
            for tool in request.get("tools", [])
        ]
        if extra := {key: request.pop(key) for key in list(request) if key not in _OPENAI_FIELDS}:
            request["extra_body"] = {**request.get("extra_body", {}), **extra}
        return request

    @override
    async def stream(
        self,
        messages: Messages,
        tool_specs: list[ToolSpec] | None = None,
        system_prompt: str | None = None,
        *,
        tool_choice: ToolChoice | None = None,
        model_state: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[StreamEvent, None]:
        """Stream conversation with the Perplexity Agent API over the pooled ``AsyncOpenAI`` client."""
        request = self._format_request(messages, tool_specs, system_prompt, tool_choice, model_state)

        async with self._get_client() as client:
            try:
                response = await client.responses.create(**request)
                yield self._format_chunk({"chunk_type": "message_start"})

                tool_calls: dict[str, _ToolCallInfo] = {}
                final_usage: Any = None
                data_type: str | None = None
                stop_reason: str | None = None
                terminated = False

                async for event in _iter_stream_events(response):
                    if isinstance(event, dict) and is_native_event(event):
                        yield {"perplexity": event}  # type: ignore[misc]
                        continue

                    kind = _field(event, "type")
                    if not isinstance(kind, str):
                        continue

                    if kind == "response.created":
                        resp_obj = _field(event, "response")
                        response_id = _field(resp_obj, "id") if resp_obj is not None else None
                        if model_state is not None and response_id:
                            model_state["response_id"] = response_id

                    elif kind in ("response.reasoning_text.delta", "response.reasoning_summary_text.delta"):
                        chunks, data_type = self._stream_switch_content("reasoning_content", data_type)
                        for chunk in chunks:
                            yield chunk
                        delta = _field(event, "delta")
                        if isinstance(delta, str):
                            yield self._format_chunk({
                                "chunk_type": "content_delta",
                                "data_type": "reasoning_content",
                                "data": delta,
                            })

                    elif kind == "response.output_text.delta":
                        chunks, data_type = self._stream_switch_content("text", data_type)
                        for chunk in chunks:
                            yield chunk
                        delta = _field(event, "delta")
                        if isinstance(delta, str):
                            yield self._format_chunk({
                                "chunk_type": "content_delta",
                                "data_type": "text",
                                "data": delta,
                            })

                    elif kind == "response.output_text.annotation.added":
                        annotation = _field(event, "annotation")
                        if isinstance(annotation, dict) and annotation.get("type") == "url_citation":
                            yield self._format_chunk({
                                "chunk_type": "content_delta",
                                "data_type": "citation",
                                "data": annotation,
                            })

                    elif kind in ("response.output_item.added", "response.output_item.done"):
                        item = _field(event, "item")
                        if item is not None and _field(item, "type") == "function_call":
                            call_id = _field(item, "call_id", "unknown")
                            arguments = _field(item, "arguments") or ""
                            existing = tool_calls.get(call_id)
                            if existing is None:
                                tool_calls[call_id] = {
                                    "name": _field(item, "name", ""),
                                    "arguments": arguments,
                                    "call_id": call_id,
                                    "item_id": _field(item, "id", ""),
                                }
                            elif arguments:
                                existing["arguments"] = arguments

                    elif kind == "response.function_call_arguments.delta":
                        delta = _field(event, "delta")
                        item_id = _field(event, "item_id")
                        if isinstance(delta, str) and item_id is not None:
                            for call_info in tool_calls.values():
                                if call_info["item_id"] == item_id:
                                    call_info["arguments"] += delta
                                    break

                    elif kind == "response.function_call_arguments.done":
                        arguments = _field(event, "arguments")
                        item_id = _field(event, "item_id")
                        if isinstance(arguments, str) and item_id is not None:
                            for call_info in tool_calls.values():
                                if call_info["item_id"] == item_id:
                                    call_info["arguments"] = arguments
                                    break

                    elif kind == "response.failed":
                        resp_obj = _field(event, "response")
                        error = _field(resp_obj, "error") if resp_obj is not None else None
                        raise _OpenAIResponsesStreamError(_field(error, "message"), _field(error, "code"))

                    elif kind == "error":
                        raise _OpenAIResponsesStreamError(_field(event, "message"), _field(event, "code"))

                    elif kind == "response.incomplete":
                        terminated = True
                        resp_obj = _field(event, "response")
                        if resp_obj is not None:
                            final_usage = _as_usage(_field(resp_obj, "usage"))
                            details = _field(resp_obj, "incomplete_details")
                            if details and _field(details, "reason") == "max_output_tokens":
                                stop_reason = "length"
                        break

                    elif kind == "response.completed":
                        terminated = True
                        resp_obj = _field(event, "response")
                        if resp_obj is not None:
                            final_usage = _as_usage(_field(resp_obj, "usage"))
                        break

                if not terminated:
                    raise httpx.RemoteProtocolError("Perplexity Agent API stream ended without a terminal event")
            except (openai.APIError, _OpenAIResponsesStreamError, httpx.TimeoutException, httpx.RemoteProtocolError) as error:
                error_kind = classify_openai_error(error)
                if error_kind == "throttling" or "overloaded" in str(error).lower():
                    logger.warning(_RATE_LIMIT_MSG)
                    raise ModelThrottledException(str(error)) from error
                if error_kind == "context_overflow":
                    logger.warning(_CONTEXT_WINDOW_OVERFLOW_MSG)
                    raise ContextWindowOverflowException(str(error)) from error
                raise

            if data_type:
                yield self._format_chunk({"chunk_type": "content_stop", "data_type": data_type})

            for call_info in tool_calls.values():
                tool_call = SimpleNamespace(
                    function=SimpleNamespace(name=call_info["name"], arguments=call_info["arguments"]),
                    id=call_info["call_id"],
                )
                yield self._format_chunk({"chunk_type": "content_start", "data_type": "tool", "data": tool_call})
                yield self._format_chunk({"chunk_type": "content_delta", "data_type": "tool", "data": tool_call})
                yield self._format_chunk({"chunk_type": "content_stop", "data_type": "tool"})

            finish_reason = "tool_calls" if tool_calls else ("length" if stop_reason == "length" else "stop")
            yield self._format_chunk({"chunk_type": "message_stop", "data": finish_reason})

            if final_usage:
                yield self._format_chunk({"chunk_type": "metadata", "data": final_usage})
