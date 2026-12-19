"""Vibe's studio on ren: the phone's Vibe page keeps what it makes in the user's library."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.api.core import studio
from agent.api.endpoints import vibe


def test_the_library_keeps_lists_serves_and_forgets_what_vibe_made(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    item = studio.keep("user-1", "speech", "gemini", "hello", "Hello", b"RIFF", "audio/wav")
    app = FastAPI()
    app.include_router(vibe.router)
    client = TestClient(app)
    assert [found["id"] for found in client.get("/vibe/library", params={"user_id": "user-1"}).json()] == [item.id]
    assert client.get(f"/vibe/library/{item.id}", params={"user_id": "user-1"}).content == b"RIFF"
    assert client.delete(f"/vibe/library/{item.id}", params={"user_id": "user-1"}).status_code == 200
    assert client.get("/vibe/library", params={"user_id": "user-1"}).json() == []


class _Media:
    def __init__(self, kind: str, data: str = "", uri: str = "", mime: str = "") -> None:
        self.type, self.data, self.uri, self.mime_type = kind, data, uri, mime


class _Step:
    def __init__(self, *content: _Media) -> None:
        self.type, self.content = "model_output", list(content)


class _Google:
    """Google's client as studio uses it: one interactions.create per make, files.download for a uri."""

    def __init__(self, *outputs: _Media) -> None:
        self.calls: list[dict] = []
        self.outputs = outputs
        self.aio = self
        self.interactions = self
        self.files = self

    async def create(self, **asked):
        from google.genai.interactions import Interaction

        self.calls.append(asked)
        interaction = Interaction.model_construct(id=f"v1_{len(self.calls)}", status="completed", steps=[_Step(*self.outputs)], output_text="la la")
        return interaction

    async def download(self, *, file: str) -> bytes:
        return f"downloaded {file}".encode()


def test_google_makes_every_picture_and_a_change_continues_its_interaction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio
    import base64

    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    google = _Google(_Media("image", base64.b64encode(b"layer1").decode(), mime="image/png"),
                     _Media("image", base64.b64encode(b"layer2").decode(), mime="image/png"))
    monkeypatch.setattr(studio, "gemini", lambda: google)
    first = asyncio.run(studio.make("user-1", "image", "gemini", "a koi pond, in layers", options={"aspect_ratio": "4:5"}))
    assert [item.model for item in first] == ["gemini-nano-banana-3"] * 2
    assert [studio.audio("user-1", item.id)[0].read_bytes() for item in first] == [b"layer1", b"layer2"]
    assert google.calls[0]["response_format"] == {"type": "image", "aspect_ratio": "4:5"}
    assert "previous_interaction_id" not in google.calls[0]
    changed = asyncio.run(studio.make("user-1", "image", "gemini", "make the water gold", source=first[0].id))
    # The model keeps working on its own result: the change continues its interaction and sends no copy of it.
    assert google.calls[1]["previous_interaction_id"] == "v1_1"
    assert google.calls[1]["input"] == [{"type": "text", "text": "make the water gold"}]
    assert changed[0].source == first[0].id


def test_a_picture_made_elsewhere_goes_to_google_as_input_and_a_clip_comes_down_by_uri(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio

    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    google = _Google(_Media("video", uri="files/abc", mime="video/mp4"))
    monkeypatch.setattr(studio, "gemini", lambda: google)
    photo = studio.upload("user-1", "dog.png", b"PNG", "image/png")
    assert photo.kind == "image"
    clip = asyncio.run(studio.make("user-1", "video", "gemini", "the dog runs", source=photo.id, options={"duration": "8s"}))[0]
    assert google.calls[0]["model"] == "gemini-omni-1.2-flash"
    assert google.calls[0]["input"][0] == {"type": "image", "data": "UE5H", "mime_type": "image/png"}
    assert google.calls[0]["response_format"] == {"type": "video", "delivery": "uri", "duration": "8s"}
    assert studio.audio("user-1", clip.id)[0].read_bytes() == b"downloaded files/abc"


def test_a_lyria_song_keeps_its_lyrics_and_asks_for_no_format(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio
    import base64

    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    google = _Google(_Media("audio", base64.b64encode(b"ID3").decode(), mime="audio/mpeg"))
    monkeypatch.setattr(studio, "gemini", lambda: google)
    song = asyncio.run(studio.make("user-1", "song", "gemini", "a night-drive synth song", model="lyria-4"))[0]
    assert "response_format" not in google.calls[0] and google.calls[0]["model"] == "lyria-4"
    assert song.text == "la la" and song.mime == "audio/mpeg"


def test_the_agents_vibe_tool_copies_what_it_made_into_the_game(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio
    import base64
    import json

    monkeypatch.setattr(studio, "LIBRARY", tmp_path / "library")
    monkeypatch.setattr(studio, "gemini", lambda: _Google(_Media("image", base64.b64encode(b"sprite").decode(), mime="image/png")))
    project = tmp_path / "game"
    tools = studio.VibeTools("user-1", project)
    said = asyncio.run(tools.vibe_create(kind="image", prompt="a pixel dog sprite"))
    made = json.loads(said.removeprefix("Made and kept in Vibe: "))
    assert Path(made[0]["project_file"]).read_bytes() == b"sprite"
    assert Path(made[0]["project_file"]).parent == project / "assets"


def test_the_models_list_elevenlabs_flows_models_from_its_sdk() -> None:
    app = FastAPI()
    app.include_router(vibe.router)
    models = TestClient(app).get("/vibe/models").json()
    assert models["gemini"]["image"] == ["gemini-nano-banana-3"]
    assert "veo-3.1-generate-001" in models["elevenlabs"]["video"]
