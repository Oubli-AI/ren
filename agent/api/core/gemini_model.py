"""Gemini model whose tool results carry their images as multimodal function-response parts.

Extends the vended ``strands.models.gemini.GeminiModel`` (subclass and override, as ``mistral_model`` and
``xai_model`` do). The vended formatter turns every non-json tool-result item into ``Part.to_json_dict()``
inside ``FunctionResponse.response`` (``strands/models/gemini.py:189-206``), so an image reaches the model as
base64 text in a JSON value, not as an image. The Gemini API documents the native form: "For Gemini 3 series
models, you can include multimodal content in the function response parts that you send to the model … include
it as one or more parts nested within the ``functionResponse`` part. Each multimodal part must contain either
``inlineData`` … or ``fileData``"; images ``image/png``, ``image/jpeg``, ``image/webp``
(https://aistudio.google.com/docs/function-calling?generate-content=true#multimodal). google-genai 2.24.0 has
``FunctionResponse.parts: list[FunctionResponsePart]`` with ``inline_data: FunctionResponseBlob``.

This subclass moves a tool result's images into ``FunctionResponse.parts`` for the models
``media_capabilities`` marks as Gemini 3 series with image input; text/json stay in ``response`` as before.

It also signs function calls the model never made. The SDK's Background Tasks hand a finished task back as a
``toolUse``/``toolResult`` pair it writes itself (``background_tasks/_background_tasks.py`` ``_deliver_ready``), with no
thought signature, and Gemini 3 answers 400 "Function call is missing a thought_signature". Google's documented
remedy for a ``functionCall`` the model didn't generate: "You can set ``thought_signature`` to
``skip_thought_signature_validator``" (https://docs.cloud.google.com/vertex-ai/generative-ai/docs/thought-signatures;
the Gemini API's FAQ gives the same value, https://aistudio.google.com/docs/thought-signatures?generate-content=true).
The model signs the first function call of every step it makes, so only a step with no signature at all gets it.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

from google import genai
from strands.models.gemini import GeminiModel
from strands.types.content import ContentBlock, Messages
from typing_extensions import override

from agent.api.core.media_capabilities import media_capability

#: Google's documented signature for a function call the model did not generate.
INJECTED_CALL_SIGNATURE = b"skip_thought_signature_validator"

#: Image MIME types the documentation lists for function-response parts.
FUNCTION_RESPONSE_IMAGE_TYPES = {"png": "image/png", "jpeg": "image/jpeg", "jpg": "image/jpeg", "webp": "image/webp"}


class RonGeminiModel(GeminiModel):
    """``GeminiModel`` that sends tool-result images as ``FunctionResponse.parts`` on Gemini 3 series models."""

    @override
    def _format_request_content(self, messages: Messages) -> list[genai.types.Content]:
        contents = super()._format_request_content(messages)
        for content in contents:
            parts = content.parts or []
            calls = [part for part in parts if part.function_call is not None]
            if content.role == "model" and calls and not any(part.thought_signature for part in parts):
                calls[0].thought_signature = INJECTED_CALL_SIGNATURE
        return contents

    @override
    def _format_request_content_part(
        self, content: ContentBlock, tool_use_id_to_name: dict[str, str], skipped: Counter[str]
    ) -> genai.types.Part:
        if "toolResult" not in content or not media_capability("gemini", self.config["model_id"]).tool_result_images:
            return super()._format_request_content_part(content, tool_use_id_to_name, skipped)
        result = content["toolResult"]
        images = [item for item in result["content"]
                  if "image" in item and item["image"]["format"] in FUNCTION_RESPONSE_IMAGE_TYPES]
        if not images:
            return super()._format_request_content_part(content, tool_use_id_to_name, skipped)
        rest: list[Any] = [item for item in result["content"] if not any(item is image for image in images)]
        part = super()._format_request_content_part(
            {"toolResult": {**result, "content": rest}}, tool_use_id_to_name, skipped
        )
        if part.function_response is None:
            raise TypeError("toolResult did not format as a function response")
        part.function_response.parts = [
            genai.types.FunctionResponsePart(inline_data=genai.types.FunctionResponseBlob(
                mime_type=FUNCTION_RESPONSE_IMAGE_TYPES[item["image"]["format"]], data=item["image"]["source"]["bytes"]))
            for item in images
        ]
        return part


__all__ = ["FUNCTION_RESPONSE_IMAGE_TYPES", "INJECTED_CALL_SIGNATURE", "RonGeminiModel"]
