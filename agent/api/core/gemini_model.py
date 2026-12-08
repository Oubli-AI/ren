"""Gemini model that signs function calls the model never made.

The SDK's Background Tasks hand a finished task back as a ``toolUse``/``toolResult`` pair it writes itself
(``background_tasks/_background_tasks.py`` ``_deliver_ready``), with no thought signature, and Gemini 3 answers 400
"Function call is missing a thought_signature". Google's documented remedy for a ``functionCall`` the model didn't
generate: "You can set ``thought_signature`` to ``skip_thought_signature_validator``"
(https://docs.cloud.google.com/vertex-ai/generative-ai/docs/thought-signatures; the Gemini API's FAQ gives the same
value, https://aistudio.google.com/docs/thought-signatures?generate-content=true). The model signs the first function
call of every step it makes, so only a step with no signature at all gets it.

Tool-result images are the SDK's own: ``GeminiModel._format_tool_result`` sends them as ``FunctionResponse.parts``.
"""
from __future__ import annotations

from google import genai
from strands.models.gemini import GeminiModel
from strands.types.content import Messages
from typing_extensions import override

#: Google's documented signature for a function call the model did not generate.
INJECTED_CALL_SIGNATURE = b"skip_thought_signature_validator"


class RonGeminiModel(GeminiModel):
    """``GeminiModel`` that signs a model step's function calls when none of them carries a signature."""

    @override
    def _format_request_content(self, messages: Messages) -> list[genai.types.Content]:
        contents = super()._format_request_content(messages)
        for content in contents:
            parts = content.parts or []
            calls = [part for part in parts if part.function_call is not None]
            if content.role == "model" and calls and not any(part.thought_signature for part in parts):
                calls[0].thought_signature = INJECTED_CALL_SIGNATURE
        return contents


__all__ = ["INJECTED_CALL_SIGNATURE", "RonGeminiModel"]
