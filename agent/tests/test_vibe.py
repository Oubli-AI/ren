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
