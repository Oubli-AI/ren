"""xAI (Grok) model for the Agent Panel: thin wrapper over ``strands_xai.xAIModel``.

Delegates streaming, gRPC transport, hosted tools, citations, and structured output directly
to the official ``strands_xai.xAIModel`` (``xai-sdk``). Adds only four verified invariants:

1. **Linear encrypted-state history** (``XAIStatePruner`` + ``without_superseded_xai_state``):
   ``strands_xai`` embeds a full serialized protobuf copy (``<!--XAI_STATE:...-->``) on every
   assistant turn and reads only the newest one. Pruning older copies prevents quadratic snapshot
   bloat; dropping the blob on ``ContextWindowOverflowException`` allows Strands'
   ``SummarizingConversationManager`` to compact the durable messages and retry.
2. **Exclude per-call injected context from durable state**: strips ``dynamic_trailing_blocks``
   inside ``_capture_xai_state`` so per-request browser context never accumulates in the blob.
3. **Structured server-tool events without text pollution**: overrides ``_format_chunk`` for
   ``data_type="server_tool"`` so ``xai_tools`` calls surface as lightweight ``{"xai": ...}``
   events instead of injecting ``[xAI Tool: ...]`` strings into the assistant text stream.
4. **Overflow error mapping & tool-result images**: maps xAI's ``input_too_large`` gRPC phrasing
   to ``ContextWindowOverflowException``, accepts ``model_info`` in ``update_config``, and forwards
   tool-result PNG/JPEG images for vision Grok models using the warmed modality cache (0 network I/O).
"""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncGenerator
from contextvars import ContextVar
from typing import Any, cast

from strands.hooks import AfterModelCallEvent, HookProvider, HookRegistry, MessageAddedEvent
from strands.types.content import ContentBlock, Message, Messages, SystemContentBlock
from strands.types.exceptions import ContextWindowOverflowException
from strands.types.streaming import StreamEvent
from strands.types.tools import ToolChoice, ToolSpec
from strands_xai import xAIModel
from strands_xai import xai as _xai
from typing_extensions import override

from agent.api.core.media_capabilities import cached_tool_result_images

logger = logging.getLogger(__name__)

#: xAI overflow phrasings that ``strands_xai==0.6.1`` does not classify.
OVERFLOW_PHRASES: tuple[str, ...] = (
    "input_too_large",
    "too long for this model's context window",
    "prompt is too long",
)

#: "Supported image file types: jpg/jpeg or png" (https://docs.x.ai/docs/guides/image-understanding).
XAI_IMAGE_FORMATS: frozenset[str] = frozenset({"png", "jpeg", "jpg"})

_IMAGE_TOOL_FUNCTIONS: frozenset[str] = frozenset({
    "search_images", "view_image", "generate_image", "image_generation",
    "imagine_text_to_image", "imagine_image_to_image",
})
_X_SEARCH_TOOL_FUNCTIONS: frozenset[str] = frozenset({
    "x_keyword_search", "x_semantic_search", "x_user_search", "x_thread_fetch", "view_x_video",
})


def is_xai_state_block(block: ContentBlock | dict[str, Any]) -> bool:
    """True when ``block`` is the adapter's serialized ``<!--XAI_STATE:...-->`` blob."""
    reasoning = block.get("reasoningContent")
    if not isinstance(reasoning, dict) or "redactedContent" not in reasoning:
        return False
    redacted = reasoning["redactedContent"]
    if isinstance(redacted, (bytes, bytearray)):
        return bytes(redacted[: len(_xai.XAI_STATE_MARKER)]) == _xai.XAI_STATE_MARKER.encode("utf-8")
    return isinstance(redacted, str) and redacted.startswith(_xai.XAI_STATE_MARKER)


def _state_positions(messages: Messages) -> list[tuple[int, int]]:
    return [
        (i, j)
        for i, message in enumerate(messages)
        for j, block in enumerate(message.get("content", []))
        if is_xai_state_block(block)
    ]


def prune_superseded_xai_state(messages: Messages) -> int:
    """Drop every xAI state blob except the newest one, in place."""
    positions = _state_positions(messages)
    if len(positions) <= 1:
        return 0
    stale = positions[:-1]
    for i, j in reversed(stale):
        del messages[i]["content"][j]
    return len(stale)


def without_superseded_xai_state(messages: Messages) -> Messages:
    """Non-mutating view of ``messages`` keeping only the newest xAI state blob."""
    positions = _state_positions(messages)
    if len(positions) <= 1:
        return messages
    stale = {(i, j) for i, j in positions[:-1]}
    stale_msgs = {i for i, _ in stale}
    return [
        message if i not in stale_msgs else {
            **message,
            "content": [b for j, b in enumerate(message.get("content", [])) if (i, j) not in stale],
        }
        for i, message in enumerate(messages)
    ]


class XAIStatePruner(HookProvider):
    """Keep only the newest xAI encrypted-state blob in ``agent.messages``; drop it on overflow."""

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(MessageAddedEvent, self._on_message_added)
        registry.add_callback(AfterModelCallEvent, self._on_after_model_call)

    def _on_after_model_call(self, event: AfterModelCallEvent) -> None:
        if event.retry or not isinstance(event.exception, ContextWindowOverflowException):
            return
        positions = _state_positions(event.agent.messages)
        for i, j in reversed(positions):
            del event.agent.messages[i]["content"][j]
        if positions:
            logger.warning("removed=<%d> | xAI state blob overflowed context window; retrying from durable messages",
                           len(positions))
            event.retry = True

    def _on_message_added(self, event: MessageAddedEvent) -> None:
        message: Message = event.message
        if message.get("role") != "assistant":
            return
        if not any(is_xai_state_block(block) for block in message.get("content", [])):
            return
        removed = prune_superseded_xai_state(event.agent.messages)
        if removed:
            logger.debug("removed=<%d> | pruned superseded xAI state blobs", removed)


def _server_tool_item_type(name: str) -> str:
    if name in _IMAGE_TOOL_FUNCTIONS:
        return "image_search_results"
    if name in _X_SEARCH_TOOL_FUNCTIONS:
        return "x_search_results"
    return "search_results"


def _server_tool_queries(raw_args: Any) -> list[str]:
    if not isinstance(raw_args, str) or not raw_args.strip():
        return []
    try:
        parsed = json.loads(raw_args)
    except ValueError:
        return []
    if not isinstance(parsed, dict):
        return []
    queries: list[str] = []
    for key in ("query", "image_description", "url"):
        val = parsed.get(key)
        if isinstance(val, str) and val.strip():
            queries.append(val.strip())
    return queries


class RonXAIModel(xAIModel):
    """Thin subclass of ``strands_xai.xAIModel`` delegating directly to native ``super().stream()``."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._durable_ctx: ContextVar[tuple[Messages, int, str | None, list[ToolSpec] | None, ToolChoice | None] | None] = (
            ContextVar("xai_durable_ctx", default=None)
        )

    @override
    def update_config(self, **model_config: Any) -> None:
        """Accept Strands' native ``model_info`` override without triggering ``strands_xai``'s unknown-key warning."""
        model_info = model_config.pop("model_info", None)
        if model_config:
            super().update_config(**model_config)
        if model_info is not None:
            self.config["model_info"] = model_info  # type: ignore[typeddict-unknown-key]

    @override
    def _format_chunk(self, event: dict[str, Any]) -> StreamEvent:
        """Emit xAI server-side tool calls as structured ``{"xai": ...}`` events instead of inline text."""
        if event.get("chunk_type") == "content_delta" and event.get("data_type") == "server_tool":
            tool_data = event.get("data") or {}
            fn_name = str(tool_data.get("name") or "web_search")
            call_id = str(tool_data.get("id") or f"xai-{fn_name}")
            item_type = _server_tool_item_type(fn_name)
            return cast(StreamEvent, {
                "xai": {
                    "type": "response.output_item.done",
                    "provider": "xai",
                    "item": {
                        "type": item_type,
                        "provider": "xai",
                        "id": call_id,
                        "call_id": call_id,
                        "name": fn_name,
                        "status": "completed",
                        "queries": _server_tool_queries(tool_data.get("arguments")),
                        "urls": [],
                        "results": [],
                    },
                }
            })
        return super()._format_chunk(event)

    @override
    def _split_user_content(self, contents: list[Any]) -> tuple[list[tuple[str, str]], list[Any]]:
        """Forward tool-result PNG/JPEG images as the next user message for vision Grok models (cached, 0 I/O)."""
        tool_results, user_parts = super()._split_user_content(contents)
        results = [content["toolResult"] for content in contents if "toolResult" in content]
        images = [
            [item for item in result["content"] if "image" in item and item["image"]["format"] in XAI_IMAGE_FORMATS]
            for result in results
        ]
        if not any(images) or not cached_tool_result_images("xai", self.config["model_id"].removeprefix("xai/")):
            return tool_results, user_parts
        parts: list[Any] = []
        for index, found in enumerate(images):
            if not found:
                continue
            tool_use_id, text = tool_results[index]
            note = f"[{len(found)} image(s) from this tool result follow in the next user message]"
            tool_results[index] = (tool_use_id, f"{text}\n{note}" if text else note)
            parts.extend(self._format_image_content(item) for item in found)
        return tool_results, [*parts, *user_parts]

    @override
    def _capture_xai_state(self, chat: Any, response: Any) -> list[str]:
        """Exclude per-call ``dynamic_trailing_blocks`` when persisting durable ``XAI_STATE``."""
        ctx = self._durable_ctx.get()
        if ctx is not None:
            messages, dynamic, resolved_sys, tool_specs, tool_choice = ctx
            if dynamic > 0 and messages:
                last = messages[-1]
                durable_messages = [*messages[:-1], {**last, "content": list(last["content"])[:-dynamic]}]
                chat = self._build_chat(self._get_client(), tool_specs, tool_choice)
                self._append_messages_to_chat(chat, durable_messages, resolved_sys)
        return super()._capture_xai_state(chat, response)

    @override
    def _handle_stream_error(self, error: Exception) -> None:
        text = str(error).lower()
        if any(phrase in text for phrase in OVERFLOW_PHRASES):
            logger.warning("error=<%s> | xAI context window overflow (input_too_large)", error)
            raise ContextWindowOverflowException(str(error)) from error
        super()._handle_stream_error(error)

    @override
    async def stream(
        self,
        messages: Messages,
        tool_specs: list[ToolSpec] | None = None,
        system_prompt: str | None = None,
        tool_choice: ToolChoice | None = None,
        *,
        system_prompt_content: list[SystemContentBlock] | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[StreamEvent, None]:
        trimmed = without_superseded_xai_state(messages)
        dynamic = int(kwargs.get("dynamic_trailing_blocks") or 0)
        resolved_sys = self._resolve_system_prompt(system_prompt, system_prompt_content) if dynamic else None
        token = self._durable_ctx.set((trimmed, dynamic, resolved_sys, tool_specs, tool_choice) if dynamic else None)
        try:
            async for event in super().stream(
                trimmed, tool_specs, system_prompt, tool_choice,
                system_prompt_content=system_prompt_content, **kwargs,
            ):
                yield event
        except ContextWindowOverflowException:
            raise
        except Exception as error:
            text = str(error).lower()
            if any(phrase in text for phrase in OVERFLOW_PHRASES):
                logger.warning("error=<%s> | xAI context window overflow (input_too_large)", error)
                raise ContextWindowOverflowException(str(error)) from error
            raise
        finally:
            self._durable_ctx.reset(token)

    @override
    async def structured_output(
        self,
        output_model: Any,
        prompt: Messages,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[dict[str, Any], None]:  # type: ignore[override]
        try:
            async for event in super().structured_output(
                output_model, without_superseded_xai_state(prompt), system_prompt, **kwargs
            ):
                yield event
        except ContextWindowOverflowException:
            raise
        except Exception as error:
            text = str(error).lower()
            if any(phrase in text for phrase in OVERFLOW_PHRASES):
                raise ContextWindowOverflowException(str(error)) from error
            raise
