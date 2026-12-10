"""NVIDIA NIM on the SDK's ``strands.models.openai.OpenAIModel`` (NIM's OpenAI-compatible endpoint).

Pictures a model can't read are Strands' own work: ``panel_agent.build_model`` sets the model's
``model_info.capabilities.accepted_mime_types`` (Strands docs, Model providers, "Model info"), so the SDK sends each such
picture as a text note, tool results included (``strands/models/_model_proxy.py``). Two NIM refusals remain here:

1. **Omit an empty ``tools`` array**: ``OpenAIModel.format_request`` always sends ``"tools": [...]``, an empty list on a
   call without tools (``openai.py`` ``format_request``; the SDK's own memory extraction and summaries make such calls).
   NIM answers ``HTTP 400 Validation: tools array cannot be empty; omit the field entirely to disable tool use`` (live
   2026-12-08).
2. **Keep a thinking-only ``assistant`` turn**: ``OpenAIModel`` skips ``reasoningContent`` and drops an ``assistant``
   message left with neither content nor tool calls, so an interrupted thinking-only turn becomes ``user -> user``.
"""
from __future__ import annotations

from typing import Any

from strands.agent.agent_metadata import AgentMetadata
from strands.models.openai import OpenAIModel
from strands.types.content import ContentBlock, Messages, SystemContentBlock
from strands.types.tools import ToolChoice, ToolSpec
from typing_extensions import override


class RonNIMModel(OpenAIModel):
    """``OpenAIModel`` on NVIDIA NIM and Telnyx Chat Completions, stripping non-OpenAI image_url.format and empty tools."""

    @classmethod
    @override
    def format_request_message_content(cls, content: ContentBlock, **kwargs: Any) -> dict[str, Any]:
        part = super().format_request_message_content(content, **kwargs)
        if part.get("type") == "image_url" and isinstance(part.get("image_url"), dict):
            part = {**part, "image_url": {k: v for k, v in part["image_url"].items() if k != "format"}}
        return part

    @classmethod
    @override
    def _format_regular_messages(cls, messages: Messages, **kwargs: Any) -> list[dict[str, Any]]:
        formatted: list[dict[str, Any]] = []
        for message in messages:
            if message["role"] == "assistant" and message["content"] and all(
                    "reasoningContent" in block for block in message["content"]):
                formatted.append({"role": "assistant", "content": ""})
            else:
                formatted.extend(super()._format_regular_messages([message], **kwargs))
        return formatted

    @override
    def format_request(
        self,
        messages: Messages,
        tool_specs: list[ToolSpec] | None = None,
        system_prompt: str | None = None,
        tool_choice: ToolChoice | None = None,
        *,
        system_prompt_content: list[SystemContentBlock] | None = None,
        agent_metadata: AgentMetadata | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        request = super().format_request(messages, tool_specs, system_prompt, tool_choice,
                                         system_prompt_content=system_prompt_content, agent_metadata=agent_metadata,
                                         **kwargs)
        if not request.get("tools"):
            request.pop("tools", None)
            request.pop("tool_choice", None)
        return request


__all__ = ["RonNIMModel"]
