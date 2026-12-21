"""Gemini Live 1 / Duplex on Live Interactions: the Strands BidiModel against a stand-in for Google's SDK session."""

from __future__ import annotations

import asyncio
import base64
from types import SimpleNamespace as Event
from typing import Any

import httpx
import pytest
from google.genai._interactions import RateLimitError
from strands.bidi.models.model import ConnectionTimeoutError
from strands.bidi.types.content import BidiMessage
from strands.bidi.types.media import AudioDelta
from strands.types.content import Messages, TextBlock
from strands.types.exceptions import ModelThrottledException
from strands.types.media import ImageBlock
from strands.types.tools import ToolResultBlock, ToolSpec

from agent.api.core.live_interactions import SILENCE, GeminiLiveInteractionsModel
from agent.api.endpoints.bidi import MODELS


class Session:
    def __init__(self, events: list[Any]) -> None:
        self.events = events
        self.sent: list[Any] = []
        self.cancelled = False

    async def send(self, payload: Any) -> None:
        self.sent.append(payload)

    async def receive(self) -> Any:
        for event in self.events:
            yield event

    async def cancel(self) -> None:
        self.cancelled = True


class Context:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.exited = False

    async def __aenter__(self) -> Session:
        return self.session

    async def __aexit__(self, *_: Any) -> None:
        self.exited = True


class Interactions:
    def __init__(self, events: list[Any] | None = None, error: Exception | None = None) -> None:
        self.events = events or []
        self.error = error
        self.created: list[dict[str, Any]] = []
        self.connected: list[tuple[str, str]] = []
        self.sessions: list[Session] = []

    async def create(self, **request: Any) -> Any:
        if self.error is not None:
            raise self.error
        self.created.append(request)
        return Event(id=f"interaction-{len(self.created)}")

    def connect(self, interaction_id: str, *, api_version: str) -> Context:
        self.connected.append((interaction_id, api_version))
        self.sessions.append(Session(self.events))
        return Context(self.sessions[-1])


def model(model_id: str = "gemini-live-1", **kwargs: Any) -> tuple[GeminiLiveInteractionsModel, Interactions]:
    built = GeminiLiveInteractionsModel(model_id=model_id, voice="Kore", client_args={"api_key": "test"}, **kwargs)
    interactions = Interactions(kwargs.pop("events", None))
    built._client = Event(aio=Event(interactions=interactions))
    return built, interactions


def test_both_models_are_offered_and_built_on_live_interactions() -> None:
    assert MODELS == ("gemini-live-1", "gemini-live-duplex-1")
    for model_id in MODELS:
        built = GeminiLiveInteractionsModel(model_id=model_id, voice="Kore", client_args={"api_key": "test"})
        assert built.model_id == model_id
        assert built.get_audio_config()["input"]["sample_rate"] == 16000
        assert built.get_audio_config()["output"]["sample_rate"] == 24000


@pytest.mark.asyncio
async def test_start_creates_the_interaction_as_google_documents_it() -> None:
    built, interactions = model(params={"generation_config": {"thinking_level": "high"}})
    spec: ToolSpec = {"name": "lookup", "description": "Look it up.", "inputSchema": {"json": {"type": "object", "$schema": "x"}}}
    history: Messages = [
        {"role": "user", "content": [{"text": "hi"}]},
        {"role": "assistant", "content": [{"text": "hello"}, {"toolUse": {"toolUseId": "1", "name": "x", "input": {}}}]},
        {"role": "user", "content": [{"toolResult": {"toolUseId": "1", "content": []}}]},
    ]
    await built.start("Be brief.", [spec], history)

    assert interactions.created == [{
        "model": "gemini-live-1",
        "store": False,
        "generation_config": {
            "audio_config": {"input_stream": "audio/pcm;rate=16000"},
            "speech_config": [{"voice": "Kore"}],
            "thinking_level": "high",
        },
        "system_instruction": "Be brief.",
        "tools": [{"type": "function", "name": "lookup", "description": "Look it up.", "parameters": spec["inputSchema"]["json"]}],
        "input": [
            {"type": "user_input", "content": [{"type": "text", "text": "hi"}]},
            {"type": "model_output", "content": [{"type": "text", "text": "hello"}]},
        ],
        "input_mode": "silent",
        "api_version": "v1beta",
    }]
    assert interactions.connected == [("interaction-1", "v1beta")]
    await built.stop()


@pytest.mark.asyncio
async def test_receive_maps_google_events_to_strands_events_in_order() -> None:
    audio = base64.b64encode(b"\x01\x02").decode()
    events = [
        Event(event_type="interaction.connected"),
        Event(event_type="output.transcript.start", transcript_id="u1", source="user"),
        Event(event_type="output.transcript.delta", transcript_id="u1", transcription_type="interim", text="wh"),
        Event(event_type="output.transcript.delta", transcript_id="u1", transcription_type="final", text="what"),
        Event(event_type="output.transcript.stop", transcript_id="u1"),
        Event(event_type="output.audio.append", data=audio),
        Event(event_type="output.transcript.start", transcript_id="m1", source="model"),
        Event(event_type="output.transcript.delta", transcript_id="m1", transcription_type="final", text="this"),
        Event(event_type="function_call", call_id="c1", name="lookup", arguments={"q": "x"}),
        Event(event_type="step.start"),
        Event(event_type="interaction.status_update", status="idle",
              usage=Event(total_input_tokens=5, total_output_tokens=7, total_tokens=12)),
        Event(event_type="interaction.requires_reconnection"),
    ]
    built, interactions = model()
    interactions.events = events
    await built.start()
    seen: list[dict[str, Any]] = []
    with pytest.raises(ConnectionTimeoutError) as raised:
        async for event in built.receive():
            seen.append(dict(event))
    assert raised.value.restart_config == {"interaction_id": "interaction-1"}
    assert [event["type"] for event in seen] == [
        "bidi_connection_start",
        "bidi_transcript_start", "bidi_transcript_delta", "bidi_transcript_stop",
        "bidi_response_start", "bidi_audio_start", "bidi_audio_delta",
        "bidi_transcript_start", "bidi_transcript_delta",
        "bidi_tool_use_blocks",
        "bidi_usage", "bidi_audio_stop", "bidi_transcript_stop", "bidi_response_stop",
    ]
    assert seen[2]["delta"] == "what" and seen[2]["role"] == "user"
    assert seen[6]["audio"] == audio and seen[6]["sample_rate"] == 24000
    assert seen[8]["role"] == "assistant"
    assert seen[9]["tool_uses"] == [{"toolUseId": "c1", "name": "lookup", "input": {"q": "x"}}]
    assert (seen[10]["input_tokens"], seen[10]["output_tokens"], seen[10]["total_tokens"]) == (5, 7, 12)
    await built.stop()


@pytest.mark.asyncio
async def test_send_uses_googles_client_events() -> None:
    built, interactions = model()
    await built.start()
    built._tool_names["c1"] = "lookup"
    await built.send(AudioDelta(format="pcm", source={"bytes": b"\x00\x01"}))
    await built.send(BidiMessage(content=[ToolResultBlock(tool_use_id="c1", status="success", content=[{"text": "done"}])]))
    await built.send(BidiMessage(content=[ImageBlock(format="jpeg", source={"bytes": b"jpg"}), TextBlock("look")]))
    assert interactions.sessions[0].sent == [
        {"event_type": "input.audio.append", "data": base64.b64encode(b"\x00\x01").decode()},
        {"event_type": "function_result", "call_id": "c1", "name": "lookup", "is_error": False, "result": {"text": "done"}},
        {"event_type": "input", "content": [
            {"type": "image", "mime_type": "image/jpeg", "data": base64.b64encode(b"jpg").decode()},
            {"type": "text", "text": "look"},
        ]},
    ]
    await built.stop()
    assert interactions.sessions[0].cancelled


@pytest.mark.asyncio
async def test_duplex_streams_frames_refuses_text_and_keeps_the_stream_alive() -> None:
    built, interactions = model("gemini-live-duplex-1")
    await built.start()
    await built.send(BidiMessage(content=[ImageBlock(format="jpeg", source={"bytes": b"jpg"})]))
    with pytest.raises(ValueError, match="no mid-session text"):
        await built.send(BidiMessage(content=[TextBlock("hi")]))
    await asyncio.sleep(0.25)
    sent = interactions.sessions[0].sent
    assert sent[0] == {"event_type": "input.video.append", "mime_type": "image/jpeg", "data": base64.b64encode(b"jpg").decode()}
    assert {"event_type": "input.audio.append", "data": SILENCE} in sent[1:]
    await built.stop()


@pytest.mark.asyncio
async def test_restart_reconnects_to_the_same_interaction() -> None:
    built, interactions = model()
    await built.start()
    await built.restart(interaction_id="interaction-1")
    assert len(interactions.created) == 1
    assert interactions.connected == [("interaction-1", "v1beta"), ("interaction-1", "v1beta")]
    assert not interactions.sessions[0].cancelled
    await built.stop()


@pytest.mark.asyncio
async def test_rate_limit_is_a_strands_throttle() -> None:
    built, interactions = model()
    response = httpx.Response(429, request=httpx.Request("POST", "https://example.invalid"))
    interactions.error = RateLimitError("quota", response=response, body=None)
    with pytest.raises(ModelThrottledException):
        await built.start()


@pytest.mark.asyncio
async def test_barge_in_comes_before_the_audio_stop_as_in_strands_google_provider() -> None:
    audio = base64.b64encode(b"\x01\x02").decode()
    built, interactions = model()
    interactions.events = [Event(event_type="output.audio.append", data=audio), Event(event_type="output.interrupted")]
    await built.start()
    seen = [dict(event)["type"] async for event in built.receive()]
    assert seen[-2:] == ["bidi_barge_in", "bidi_audio_stop"]
    await built.stop()


@pytest.mark.asyncio
async def test_gemini_live_1_usage_update_is_a_usage_event_like_strands_google_provider() -> None:
    from google.genai._gaos.google_genai import _parse_server_event

    built, interactions = model()
    interactions.events = [_parse_server_event({"event_type": "usage_update", "usage": {
        "total_input_tokens": 5, "total_output_tokens": 7, "total_tokens": 15, "total_thought_tokens": 3,
        "input_tokens_by_modality": [{"modality": "audio", "tokens": 5}],
        "output_tokens_by_modality": [{"modality": "audio", "tokens": 7}],
    }})]
    await built.start()
    seen = [dict(event) async for event in built.receive()]
    assert seen[-1] == {
        "type": "bidi_usage", "input_tokens": 5, "output_tokens": 7, "total_tokens": 15,
        "input_token_details": {"audio": 5}, "output_token_details": {"audio": 7, "reasoning": 3},
    }
    await built.stop()
