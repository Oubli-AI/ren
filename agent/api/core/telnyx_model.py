"""Telnyx Inference on the SDK's OpenAI Responses and Chat Completions models.

Telnyx serves OpenAI-compatible endpoints under ``https://api.telnyx.com/v2/ai/openai``:
- Most default-tier models serve ``POST /responses`` (``OpenAIResponsesModel`` with ``stateful=False``,
  https://developers.telnyx.com/api-reference/openai-chat/create-an-openai-compatible-response).
- ``moonshotai/Kimi-K3.1-Pro`` (``TELNYX_CHAT_COMPLETIONS_MODELS``) serves ``POST /chat/completions`` only
  (``POST /responses`` returns ``422 {"code": "10027", "detail": "Error code: 404"}``, verified live 2026-11-14), on
  ``RonNIMModel`` (``OpenAIModel`` with the same two Chat Completions refusals as NIM).

Pictures a model can't read: ``panel_agent.build_model`` sets ``model_info.capabilities.accepted_mime_types`` from
Telnyx's ``is_vision_supported`` catalogue flag (``media_capabilities``), and Strands sends them as a text note.
"""
from __future__ import annotations

#: Telnyx models whose upstream deployment serves ``POST /chat/completions`` rather than ``POST /responses``.
TELNYX_CHAT_COMPLETIONS_MODELS: frozenset[str] = frozenset({
    "moonshotai/Kimi-K3.1-Pro",
})

__all__ = ["TELNYX_CHAT_COMPLETIONS_MODELS"]
