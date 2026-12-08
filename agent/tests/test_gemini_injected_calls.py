"""Function calls the model never made (the SDK's Background Tasks hand-back) carry Google's documented signature."""
from __future__ import annotations

import base64

from strands.types.content import Messages

from agent.api.core.gemini_model import INJECTED_CALL_SIGNATURE, RonGeminiModel


def test_only_a_step_the_model_did_not_sign_gets_the_documented_signature():
    model = RonGeminiModel(client_args={"api_key": "gemini-offline-test"}, model_id="gemini-3.5-flash-lite")
    signed = base64.b64encode(b"model-signature").decode("ascii")
    messages: Messages = [
        {"role": "user", "content": [{"text": "Research this in the background."}]},
        {"role": "assistant", "content": [
            {"toolUse": {"name": "subagent", "toolUseId": "call_1", "input": {}, "reasoningSignature": signed}},
            {"toolUse": {"name": "web_search", "toolUseId": "call_2", "input": {}}}]},
        {"role": "user", "content": [
            {"toolResult": {"toolUseId": "call_1", "status": "success", "content": [{"text": "started"}]}},
            {"toolResult": {"toolUseId": "call_2", "status": "success", "content": [{"text": "ok"}]}}]},
        # Background Tasks' own pair (_deliver_ready): no signature from the model.
        {"role": "assistant", "content": [
            {"toolUse": {"name": "strands_manage_background_task", "toolUseId": "task_1",
                         "input": {"mode": "get", "task_id": "task_1"}}}]},
        {"role": "user", "content": [
            {"toolResult": {"toolUseId": "task_1", "status": "success", "content": [{"text": "done"}]}}]},
    ]
    contents = model._format_request_content(messages)
    model_step, _, injected, _ = contents[1:]
    assert [part.thought_signature for part in model_step.parts or []] == [b"model-signature", None]
    assert [part.thought_signature for part in injected.parts or []] == [INJECTED_CALL_SIGNATURE]
    assert all(part.thought_signature is None for part in contents[0].parts or [])
