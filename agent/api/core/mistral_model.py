"""Mistral chat-completions model extending Strands' native ``MistralModel``.

Reuses Strands 1.68.0's native ``MistralModel`` request formatting, ``CacheConfig`` prompt-cache
routing, and ``ThinkChunk`` handling while keeping only verified SDK gaps:

1. **Pooled ``Mistral`` client reuse**: avoids constructing a fresh ``Mistral`` client and hook
   stack on every turn (backed by ``shared_http_client()`` from ``provider_clients.py``).
2. **``reasoning_effort`` + ``ThinkChunk.signature``**: forwards ``reasoning_effort`` (with a
   ``BeforeRequestHook`` for ``max``, which ``mistralai==2.10.1``'s literal enum omits) and
   preserves ``ThinkChunk.signature`` on multi-turn replay.
3. **Index-based ``ToolCall`` stream assembly**: Strands 1.68.0 groups tool deltas by ``tool_call.id``
   (``strands/models/mistral.py:600``), which merges continuation fragments whose omitted ``id``
   defaults to ``"null"``. ``_ToolCallAssembler`` correlates fragments by ``index`` and refuses to
   dispatch partial/errored calls.
4. **Tool-result images for vision models & status-code error classification**: attaches tool-result
   images from the warmed modality cache (0 hot-path HTTP I/O) and classifies 429/503 via HTTP status.
"""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, TypeVar, cast

import httpx
from mistralai.client import Mistral
from mistralai.client._hooks.types import BeforeRequestContext, BeforeRequestHook
from mistralai.client.errors import MistralError
from pydantic import BaseModel
from strands.agent.agent_metadata import AgentMetadata
from strands.models.mistral import MistralModel
from strands.types.content import Messages
from strands.types.exceptions import ContextWindowOverflowException, ModelThrottledException
from strands.types.streaming import StreamEvent
from strands.types.tools import ToolChoice, ToolResult, ToolSpec
from typing_extensions import override

from agent.api.core.media_capabilities import cached_tool_result_images

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_SDK_MISTRAL = Mistral
SDK_REASONING_EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh")
SDK_MISSING_TOOL_CALL_ID = "null"
THROTTLE_STATUS_CODES = frozenset({429, 503})


class MistralStreamError(RuntimeError):
    """Raised when the Mistral stream cannot produce a valid executable assistant message."""


class _ToolCallAssembler:
    """Correlate streamed ``ToolCall`` fragments by ``index`` into validated complete calls."""

    def __init__(self) -> None:
        self._calls: dict[int, dict[str, Any]] = {}

    @property
    def active(self) -> bool:
        return bool(self._calls)

    def add(self, fragment: Any) -> None:
        fields_set = set(getattr(fragment, "model_fields_set", None) or ())
        raw_index = getattr(fragment, "index", None)
        index = int(raw_index) if isinstance(raw_index, int) else 0
        raw_id = getattr(fragment, "id", None)
        tool_id = (
            raw_id
            if ("id" in fields_set and isinstance(raw_id, str) and raw_id and raw_id != SDK_MISSING_TOOL_CALL_ID)
            else None
        )
        function = getattr(fragment, "function", None)
        name = getattr(function, "name", None) or None
        arguments = getattr(function, "arguments", None)

        call = self._calls.get(index)
        if call is None:
            call = self._calls[index] = {"id": None, "name": None, "text": None, "object": None}
        if tool_id is not None:
            if call["id"] is not None and call["id"] != tool_id:
                raise MistralStreamError(f"tool call index {index} carries two ids ({call['id']!r}, {tool_id!r})")
            call["id"] = tool_id
        if name:
            if call["name"] is not None and call["name"] != name:
                raise MistralStreamError(f"tool call index {index} carries two names ({call['name']!r}, {name!r})")
            call["name"] = name
        if isinstance(arguments, dict):
            if call["text"] or call["object"] is not None:
                raise MistralStreamError(f"tool call index {index} mixes object and string arguments")
            call["object"] = arguments
        elif isinstance(arguments, str) and arguments:
            if call["object"] is not None:
                raise MistralStreamError(f"tool call index {index} mixes object and string arguments")
            call["text"] = (call["text"] or "") + arguments

    def complete(self) -> list[tuple[str, str, str]]:
        out: list[tuple[str, str, str]] = []
        for index, call in self._calls.items():
            if not call["id"] or not call["name"]:
                raise MistralStreamError(f"tool call index {index} never received a tool id and name")
            if call["object"] is not None:
                arguments = json.dumps(call["object"], ensure_ascii=False)
            else:
                text = (call["text"] or "").strip()
                if not text:
                    arguments = "{}"
                else:
                    try:
                        parsed = json.loads(text)
                    except ValueError as exc:
                        raise MistralStreamError(
                            f"tool call {call['name']} ({call['id']}) has incomplete or invalid argument JSON"
                        ) from exc
                    if not isinstance(parsed, dict):
                        raise MistralStreamError(
                            f"tool call {call['name']} ({call['id']}) arguments are not a JSON object"
                        )
                    arguments = text
            out.append((call["id"], call["name"], arguments))
        return out


class _MistralReasoningEffortHook(BeforeRequestHook):
    """Re-insert a ``reasoning_effort`` value omitted by ``mistralai==2.10.1``'s literal enum (``max``)."""

    def __init__(self, effort: str) -> None:
        self.effort = effort

    def before_request(self, hook_ctx: BeforeRequestContext, request: httpx.Request) -> httpx.Request:
        if hook_ctx.operation_id not in ("chat_completion_v1_chat_completions_post", "stream_chat"):
            if not request.url.path.endswith("/v1/chat/completions"):
                return request
        try:
            body = json.loads(request.content or b"{}")
        except ValueError:
            return request
        if body.get("reasoning_effort") == self.effort:
            return request
        body["reasoning_effort"] = self.effort
        headers = dict(request.headers)
        headers.pop("content-length", None)
        return httpx.Request(
            request.method,
            request.url,
            headers=headers,
            content=json.dumps(body, separators=(",", ":")).encode("utf-8"),
            extensions=request.extensions,
        )


def _piece_parts(content: Any) -> list[tuple[str, str, str | None]]:
    """Extract ``(kind, text, signature)`` tuples from Mistral string or ThinkChunk/TextChunk content."""
    if isinstance(content, str):
        return [("text", content, None)] if content else []
    parts: list[tuple[str, str, str | None]] = []
    for piece in content or []:
        kind = piece.get("type") if isinstance(piece, dict) else getattr(piece, "type", None)
        if kind == "thinking":
            inner = piece.get("thinking", []) if isinstance(piece, dict) else (getattr(piece, "thinking", None) or [])
            text = "".join(
                t for item in inner
                if (t := (item.get("text") if isinstance(item, dict) else getattr(item, "text", None)))
            )
            sig = piece.get("signature") if isinstance(piece, dict) else getattr(piece, "signature", None)
            signature = sig if isinstance(sig, str) and sig else None
            if text or signature:
                parts.append(("reasoning", text, signature))
        elif kind == "text":
            text = piece.get("text") if isinstance(piece, dict) else getattr(piece, "text", None)
            if text:
                parts.append(("text", text, None))
    return parts


class RonMistralModel(MistralModel):
    """Streamlined ``MistralModel`` with pooled client reuse, ``reasoning_effort``, and indexed tool calls."""

    def __init__(self, *args: Any, reasoning_effort: str | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.reasoning_effort = reasoning_effort
        self._pooled_client: Mistral | None = None

    def _build_client(self) -> Mistral:
        client = Mistral(**self.client_args)
        if self.reasoning_effort and self.reasoning_effort not in SDK_REASONING_EFFORTS:
            client.sdk_configuration.__dict__["_hooks"].register_before_request_hook(
                _MistralReasoningEffortHook(self.reasoning_effort)
            )
        return client

    @asynccontextmanager
    async def _get_client(self) -> AsyncIterator[Any]:
        """Reuse one ``Mistral`` client across turns when backed by a caller-supplied ``async_client``."""
        if Mistral is _SDK_MISTRAL and self.client_args.get("async_client") is not None:
            if self._pooled_client is None:
                self._pooled_client = self._build_client()
            yield self._pooled_client
            return
        async with self._build_client() as client:
            yield client

    @override
    def _format_request_messages(self, messages: Messages, system_prompt: str | None = None) -> list[dict[str, Any]]:
        """Parent formatter plus ``ThinkChunk.signature`` preservation on stored reasoning blocks."""
        formatted = super()._format_request_messages(messages, system_prompt)
        # Attach signatures only when any assistant reasoning block actually carries one.
        sigs = [
            block["reasoningContent"]["reasoningText"]["signature"]
            for msg in messages if msg["role"] == "assistant"
            for block in msg["content"]
            if "reasoningContent" in block
            and (block["reasoningContent"].get("reasoningText") or {}).get("text")
            and (block["reasoningContent"].get("reasoningText") or {}).get("signature")
        ]
        if not sigs:
            return formatted
        sig_iter = iter([
            (block["reasoningContent"].get("reasoningText") or {}).get("signature")
            for msg in messages if msg["role"] == "assistant"
            for block in msg["content"]
            if "reasoningContent" in block and (block["reasoningContent"].get("reasoningText") or {}).get("text")
        ])
        for out_msg in formatted:
            if out_msg.get("role") != "assistant" or not isinstance(out_msg.get("content"), list):
                continue
            for chunk in out_msg["content"]:
                if isinstance(chunk, dict) and chunk.get("type") == "thinking":
                    sig = next(sig_iter, None)
                    if sig:
                        chunk["signature"] = sig
        return formatted

    @override
    def format_request(
        self,
        messages: Messages,
        tool_specs: list[ToolSpec] | None = None,
        system_prompt: str | None = None,
        agent_metadata: AgentMetadata | None = None,
    ) -> dict[str, Any]:
        request = super().format_request(messages, tool_specs, system_prompt, agent_metadata)
        if self.reasoning_effort:
            request["reasoning_effort"] = self.reasoning_effort
        return request

    @override
    def _format_request_tool_message(self, tool_result: ToolResult) -> dict[str, Any]:
        message = super()._format_request_tool_message(tool_result)
        images = [self._format_request_message_content(item) for item in tool_result["content"] if "image" in item]
        if not images or not cached_tool_result_images("mistral", self.config["model_id"]):
            return message
        text = message["content"]
        message["content"] = [*([{"type": "text", "text": text}] if text else []), *images]
        return message

    @override
    async def stream(
        self,
        messages: Messages,
        tool_specs: list[ToolSpec] | None = None,
        system_prompt: str | None = None,
        *,
        tool_choice: ToolChoice | None = None,
        agent_metadata: AgentMetadata | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[StreamEvent, None]:
        request = self.format_request(messages, tool_specs, system_prompt, agent_metadata)
        self._apply_tool_choice(request, tool_choice)

        if not self.config.get("stream", True):
            try:
                async with self._get_client() as client:
                    response = await client.chat.complete_async(**request)
            except Exception as e:
                classified = self._classify(e)
                raise classified if classified is e else classified from e
            for event in self._complete_events(response):
                yield event
            return

        try:
            async with self._get_client() as client:
                stream_response = await client.chat.stream_async(**request)
                yield self.format_chunk({"chunk_type": "message_start"})

                open_block: str | None = None
                assembler = _ToolCallAssembler()
                finished = False
                usage: Any = None

                async for chunk in stream_response:
                    data = getattr(chunk, "data", None)
                    if data is None or not getattr(data, "choices", None):
                        continue
                    if getattr(data, "usage", None):
                        usage = data.usage
                    if finished:
                        continue
                    choice = data.choices[0]
                    delta = getattr(choice, "delta", None)
                    if delta is not None:
                        for kind, text, sig in _piece_parts(getattr(delta, "content", None)):
                            if open_block != kind:
                                if open_block is not None:
                                    yield self.format_chunk({"chunk_type": "content_stop", "data_type": "text"})
                                yield self.format_chunk({"chunk_type": "content_start", "data_type": "text"})
                                open_block = kind
                            if kind == "reasoning":
                                if text:
                                    yield {"contentBlockDelta": {"delta": {"reasoningContent": {"text": text}}}}
                                if sig:
                                    yield {"contentBlockDelta": {"delta": {"reasoningContent": {"signature": sig}}}}
                            else:
                                yield self.format_chunk({"chunk_type": "content_delta", "data_type": "text", "data": text})

                        fragments = getattr(delta, "tool_calls", None)
                        if isinstance(fragments, list):
                            for fragment in fragments:
                                assembler.add(fragment)

                    finish_reason = getattr(choice, "finish_reason", None)
                    if finish_reason:
                        finished = True
                        if open_block is not None:
                            yield self.format_chunk({"chunk_type": "content_stop", "data_type": "text"})
                            open_block = None
                        for event in self._terminate(str(finish_reason), assembler):
                            yield event

                if not finished:
                    if assembler.active:
                        raise MistralStreamError("provider closed stream before finish_reason with buffered tool call")
                    if open_block is not None:
                        yield self.format_chunk({"chunk_type": "content_stop", "data_type": "text"})
                    yield self.format_chunk({"chunk_type": "message_stop", "data": "stop"})

                if usage is not None:
                    yield self.format_chunk({"chunk_type": "metadata", "data": usage})
        except MistralStreamError:
            raise
        except Exception as e:
            classified = self._classify(e)
            raise classified if classified is e else classified from e

    @override
    async def structured_output(
        self, output_model: type[T], prompt: Messages, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncGenerator[dict[str, T | Any], None]:
        tool_spec: ToolSpec = {
            "name": f"extract_{output_model.__name__.lower()}",
            "description": f"Extract structured data in the format of {output_model.__name__}",
            "inputSchema": {"json": output_model.model_json_schema()},
        }
        request = self.format_request(messages=prompt, tool_specs=[tool_spec], system_prompt=system_prompt)
        request["tool_choice"] = "any"
        request["parallel_tool_calls"] = False
        request.pop("stream", None)
        try:
            async with self._get_client() as client:
                response = await client.chat.complete_async(**request)
        except Exception as e:
            classified = self._classify(e)
            raise classified if classified is e else classified from e
        choices = getattr(response, "choices", None) or []
        message = getattr(choices[0], "message", None) if choices else None
        assembler = _ToolCallAssembler()
        for fragment in getattr(message, "tool_calls", None) or []:
            assembler.add(fragment)
        try:
            calls = assembler.complete()
        except MistralStreamError as e:
            raise ValueError(f"Failed to parse tool call arguments into model: {e}") from e
        if not calls:
            raise ValueError("No tool calls found in response")
        try:
            yield {"output": output_model(**json.loads(calls[0][2]))}
        except (TypeError, ValueError) as e:
            raise ValueError(f"Failed to parse tool call arguments into model: {e}") from e

    def _complete_events(self, response: Any) -> list[StreamEvent]:
        events: list[StreamEvent] = [self.format_chunk({"chunk_type": "message_start"})]
        choices = getattr(response, "choices", None) or []
        if not choices:
            raise MistralStreamError("the provider returned no choices")
        choice = choices[0]
        message = getattr(choice, "message", None)
        for kind, text, sig in _piece_parts(getattr(message, "content", None)):
            events.append(self.format_chunk({"chunk_type": "content_start", "data_type": "text"}))
            if kind == "reasoning":
                if text:
                    events.append({"contentBlockDelta": {"delta": {"reasoningContent": {"text": text}}}})
                if sig:
                    events.append({"contentBlockDelta": {"delta": {"reasoningContent": {"signature": sig}}}})
            else:
                events.append(self.format_chunk({"chunk_type": "content_delta", "data_type": "text", "data": text}))
            events.append(self.format_chunk({"chunk_type": "content_stop", "data_type": "text"}))
        assembler = _ToolCallAssembler()
        for fragment in getattr(message, "tool_calls", None) or []:
            assembler.add(fragment)
        events.extend(self._terminate(str(getattr(choice, "finish_reason", None) or "stop"), assembler))
        if (usage := getattr(response, "usage", None)) is not None:
            events.append(self.format_chunk({"chunk_type": "metadata", "data": usage}))
        return events

    def _terminate(self, finish_reason: str, assembler: _ToolCallAssembler) -> list[StreamEvent]:
        if finish_reason == "error":
            raise MistralStreamError("provider reported finish_reason=error for this turn")
        if finish_reason == "length":
            return [self.format_chunk({"chunk_type": "message_stop", "data": "length"})]
        events: list[StreamEvent] = []
        if assembler.active:
            if finish_reason not in ("tool_calls", "stop"):
                raise MistralStreamError(f"provider ended turn with finish_reason={finish_reason!r} and buffered tool call")
            for tool_id, name, arguments in assembler.complete():
                events.append({"contentBlockStart": {"start": {"toolUse": {"name": name, "toolUseId": tool_id}}}})
                events.append({"contentBlockDelta": {"delta": {"toolUse": {"input": arguments}}}})
                events.append(self.format_chunk({"chunk_type": "content_stop", "data_type": "tool"}))
            events.append(self.format_chunk({"chunk_type": "message_stop", "data": "tool_calls"}))
            return events
        events.append(self.format_chunk({"chunk_type": "message_stop", "data": finish_reason}))
        return events

    @staticmethod
    def _apply_tool_choice(request: dict[str, Any], tool_choice: ToolChoice | None) -> None:
        if tool_choice is None:
            return
        if "auto" in tool_choice:
            request["tool_choice"] = "auto"
        elif "any" in tool_choice:
            request["tool_choice"] = "any"
        elif "tool" in tool_choice:
            name = cast(dict[str, Any], tool_choice)["tool"].get("name")
            if not name:
                raise ValueError("tool_choice.tool requires a name")
            request["tool_choice"] = {"type": "function", "function": {"name": name}}
        else:
            raise ValueError(f"unsupported tool_choice {tool_choice!r}")

    def _classify(self, error: Exception) -> Exception:
        text = str(error).lower()
        if isinstance(error, MistralError):
            if error.status_code in THROTTLE_STATUS_CODES:
                return ModelThrottledException(str(error))
            body = (error.body or "").lower()
            if any(message in body or message in text for message in self.OVERFLOW_MESSAGES):
                return ContextWindowOverflowException(str(error))
            return error
        if any(message in text for message in self.OVERFLOW_MESSAGES):
            return ContextWindowOverflowException(str(error))
        return error
