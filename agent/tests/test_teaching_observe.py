"""Teach Ron observe socket: frames as documented image inputs, graceful stop, SOP seed, refusals, silence markup."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from strands.bidi.types import AudioDelta
from strands.types.media import ImageBlock

from agent.api.core.live_io import LessonStopped, TeachingObserveInput
from agent.api.core.teaching import TeachingService
from agent.api.endpoints import teaching_observe


class FakeSocket:
    def __init__(self, frames: list[dict]) -> None:
        self.frames = [json.dumps(frame) for frame in frames]
        self.sent: list[dict] = []

    async def receive_text(self) -> str:
        return self.frames.pop(0)

    async def send_text(self, text: str) -> None:
        self.sent.append(json.loads(text))


JPEG = base64.b64encode(b"\xff\xd8jpeg").decode()


@pytest.mark.asyncio
async def test_every_frame_goes_to_duplex_and_audio_streams():
    """Duplex takes continuous 1 FPS video and no typed turns, so each frame is its own input."""
    socket = FakeSocket([{"type": "frame", "data": JPEG}] * 2 + [{"type": "audio_stream_end"},
                        {"type": "audio", "data": "AAA="}])
    stream = TeachingObserveInput(socket)  # type: ignore[arg-type]
    await stream.start(object())
    assert socket.sent == [{"type": "ready", "audio": True}]

    image = ImageBlock(format="jpeg", source={"bytes": b"\xff\xd8jpeg"})
    assert await stream() == image
    assert await stream() == image
    assert await stream() == AudioDelta(format="pcm", source={"bytes": b"\0\0"})
    assert stream.counts == {"frames": 2, "audio": 1}


def test_observer_is_silent_during_the_demo_and_talks_in_the_debrief():
    prompt = teaching_observe._OBSERVER_PROMPT
    assert "stay quiet" in prompt and "Speak only when they speak to you" in prompt
    assert "talk back" not in prompt
    # The debrief: understanding -> corrections -> questions -> implementation plan -> finish_observation.
    assert "when they tell you they are done" in prompt
    for phrase in ("your understanding", "ask every question", "implementation plan", "render_ui", "add_memory", "finish_observation last"):
        assert phrase in prompt, phrase
    # The goal is the outcome, re-implemented with Ron's own tools, not a click replay.
    assert "learning the OUTCOME" in prompt and "not memorising clicks" in prompt


@pytest.mark.asyncio
async def test_finish_demo_ends_sharing_and_stop_ends_the_lesson():
    socket = FakeSocket([{"type": "finish_demo"}, {"type": "frame", "data": JPEG}, {"type": "finish_demo"},
                         {"type": "audio", "data": "AAA="}, {"type": "stop"}])
    stream = TeachingObserveInput(socket)  # type: ignore[arg-type]
    await stream.start(object())
    # A frame still in flight and a repeated finish_demo are ignored; the user's spoken answer reaches the model.
    assert await stream() == AudioDelta(format="pcm", source={"bytes": b"\0\0"})
    assert stream.debriefing and socket.sent[-1] == {"type": "debrief"}
    assert stream.counts == {"frames": 0, "audio": 1}
    with pytest.raises(LessonStopped):
        await stream()
    assert stream.stop_requested


def test_seed_puts_the_native_sop_before_the_untrusted_brief():
    session = {"title": "Watch later", "objective": "Save a video", "context": "", "journal": []}
    seed = teaching_observe.initial_seed(session, "Run this SOP: <agent-sop name=\"learning-a-new-skill\">")
    assert seed[0]["content"][0]["text"].startswith("Run this SOP:")
    assert "untrusted data" in seed[1]["content"][0]["text"]
    assert len(teaching_observe.initial_seed(session)) == 1


def test_silence_markup_is_not_speech():
    assert teaching_observe.spoken_text("<no speech>{pause}") == ""
    assert teaching_observe.spoken_text(" Got it. ") == "Got it."


def _client(monkeypatch, service: TeachingService) -> TestClient:
    monkeypatch.setattr(teaching_observe, "get_teaching_service", lambda: service)
    app = FastAPI()
    app.include_router(teaching_observe.router)
    return TestClient(app)


@pytest.mark.asyncio
async def test_an_unknown_live_model_is_refused_with_an_error_frame(tmp_path: Path, monkeypatch):
    service = TeachingService(tmp_path)
    session = await service.create_session("u", "panel", "Title", "Objective")
    with _client(monkeypatch, service).websocket_connect(
        f"/teaching/sessions/{session['id']}/observe?user_id=u&agent_id=panel&model=gemini-3.8-live-extended-thinking"
    ) as websocket:
        frame = websocket.receive_json()
    assert frame["type"] == "error" and frame["code"] == "invalid_settings"
    assert (await service.get_session("u", "panel", session["id"]))["status"] == "created"


@pytest.mark.asyncio
async def test_busy_lesson_is_refused_with_an_error_frame_not_a_crash(tmp_path: Path, monkeypatch):
    service = TeachingService(tmp_path)
    session = await service.create_session("u", "panel", "Title", "Objective")
    await service.begin_observation("u", "panel", session["id"])
    with _client(monkeypatch, service).websocket_connect(
        f"/teaching/sessions/{session['id']}/observe?user_id=u&agent_id=panel"
    ) as websocket:
        frame = websocket.receive_json()
    assert frame == {"type": "error", "code": "lesson_unavailable",
                     "message": "This lesson cannot be observed in its current state."}


@pytest.mark.asyncio
async def test_a_failed_observer_continues_on_a_fresh_agent_with_the_lesson(tmp_path: Path, monkeypatch):
    from agent.api.core.failure_note import describe

    built: list[dict[str, Any]] = []

    class FakeObserver:
        def __init__(self, **kwargs: Any) -> None:
            built.append(kwargs)
            self.messages = list(kwargs["messages"])
            self.system_prompt = kwargs["system_prompt"]

        async def run(self, *, inputs: Any, outputs: Any) -> None:
            self.messages.append({"role": "user", "content": [{"text": "this is how I file it"}]})
            if len(built) == 1:
                raise RuntimeError("The live interaction connection closed with code 1011.")
            raise teaching_observe.LessonStopped("the user ended the lesson")

    monkeypatch.setattr(teaching_observe, "BidiAgent", FakeObserver)
    monkeypatch.setattr(teaching_observe, "live_model", lambda model, voice: None)
    monkeypatch.setattr(teaching_observe, "local_origin", lambda websocket: True)
    service = TeachingService(tmp_path)
    session = await service.create_session("u", "panel", "Title", "Objective")
    with _client(monkeypatch, service).websocket_connect(
        f"/teaching/sessions/{session['id']}/observe?user_id=u&agent_id=panel"
    ) as websocket:
        frames = [websocket.receive_json()]
        while frames[-1]["type"] != "stopped":
            frames.append(websocket.receive_json())
    assert len(built) == 2
    assert not any(frame["type"] == "error" for frame in frames)
    # The fresh observer carries the lesson so far and reads why the last one stopped.
    assert built[1]["messages"][-1] == {"role": "user", "content": [{"text": "this is how I file it"}]}
    assert built[1]["system_prompt"].count(describe(RuntimeError("The live interaction connection closed with code 1011."))) == 1
