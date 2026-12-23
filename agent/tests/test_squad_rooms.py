"""Squad's live rooms: the passes, the speakers' instructions and the invitations. No LiveKit server is reached."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from livekit import api
import pytest

from agent.api.core import config as app_config
from agent.api.core import deep_research, rooms
from agent.api.core.projects import ProjectIdentity, project_identity
from agent.api.main import app
from agent.rooms.cast import Cast, JobMetadata

HOSTS = [{"name": "Ana", "voice": "flux-sienna-en", "about": "Asks."}, {"name": "Ben", "voice": "flux-cole-en", "about": "Explains."}]
EVIDENCE = [{"id": "e1", "claim": "The Moon pulls.", "source": "NOAA", "url": "https://example.com"}]
TABLE = {"topic": "Tidal power", "moderator": {"name": "Mo", "voice": "flux-heather-en", "about": "Keeps it fair."},
         "experts": [{**HOSTS[0], "position": "Build it."}, {**HOSTS[1], "position": "Too costly."}],
         "questions": ["Is it worth it?"], "evidence": EVIDENCE}
EPISODE = {"title": "Tides", "hosts": HOSTS, "evidence": EVIDENCE,
           "lines": [{"host": "Ana", "text": "Why twice?", "file": "lines/a.mp3"}]}
SECRET = "a-secret-that-is-long-enough-to-sign-with"


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(app_config, "RON_DEEP_RESEARCH_ARTIFACTS_DIR", tmp_path)
    for name, value in (("LIVEKIT_URL", "wss://x.livekit.cloud"), ("LIVEKIT_API_KEY", "key"), ("LIVEKIT_API_SECRET", SECRET)):
        monkeypatch.setattr(app_config, name, value)
    for folder, file, saved in (("podcast", "episode.json", EPISODE), ("round_table", "table.json", TABLE)):
        (tmp_path / "dr-1" / folder).mkdir(parents=True)
        (tmp_path / "dr-1" / folder / file).write_text(json.dumps(saved))
    now = "2026-12-23T00:00:00+00:00"
    run = deep_research.Run(meta={
        "session_id": "dr-1", "user_id": "tim", "query": "q", "context": "", "title": "Tides", "depth": "fast",
        "outcomes": ["podcast", "round_table"], "applications": {}, "status": "completed", "active": False,
        "created_at": now, "updated_at": now, "completed_at": now, "error": None, "document_id": None,
        "selection": {"provider": "mistral", "model_id": "mistral-5-flash", "reasoning_effort": None}})
    monkeypatch.setitem(deep_research._RUNS, ("tim", "dr-1"), run)
    return TestClient(app)


def _sign_in(email: str, *, guest: bool = False) -> None:
    app.dependency_overrides[project_identity] = lambda: ProjectIdentity("u2", "jwt", "", "", guest=guest, email=email)


@pytest.fixture(autouse=True)
def _signed_out() -> object:
    yield
    app.dependency_overrides.pop(project_identity, None)


@pytest.mark.parametrize(("kind", "folder", "names"), [
    ("podcast", "podcast", ["Ana", "Ben"]), ("screening", "podcast", ["Ana", "Ben"]), ("round_table", "round_table", ["Mo", "Ana", "Ben"])])
def test_the_owner_opens_a_room_with_its_speakers(
    client: TestClient, tmp_path: Path, kind: str, folder: str, names: list[str]
) -> None:
    answer = client.post(f"/deep-research/runs/dr-1/rooms/{kind}?user_id=tim", json={"name": "Tim"})
    assert answer.status_code == 200 and answer.json()["url"] == "wss://x.livekit.cloud"
    claims = api.TokenVerifier("key", SECRET).verify(answer.json()["token"])
    assert (claims.identity, claims.name, claims.video and claims.video.room) == ("tim", "Tim", f"dr-1-{kind}")
    assert claims.room_config is not None
    dispatch = claims.room_config.agents[0]
    assert dispatch.agent_name == "oubli-rooms"
    assert JobMetadata.model_validate_json(dispatch.metadata) == JobMetadata.model_validate({"run": "dr-1", "folder": folder, "kind": kind})
    cast = Cast.model_validate_json((tmp_path / "dr-1" / folder / f"{kind}.room.json").read_text())
    assert [seat.name for seat in cast.seats] == names and cast.evidence == ["e1"]
    assert cast.model.model == "mistral-5-flash" and cast.model.plugin == "mistralai"
    assert all("[e1] The Moon pulls. (NOAA)" in seat.instructions for seat in cast.seats)
    assert [line.host for line in cast.lines] == ([] if kind == "round_table" else ["Ana"])
    if kind != "round_table":
        assert "1. Ana: Why twice?" in cast.seats[1].instructions
    else:
        assert "Your position: Too costly." in cast.seats[2].instructions


def test_a_room_needs_its_run_and_an_account(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    assert client.post("/deep-research/runs/dr-1/rooms/podcast?user_id=someone", json={"name": ""}).status_code == 404
    monkeypatch.setattr(app_config, "LIVEKIT_URL", "")
    assert client.post("/deep-research/runs/dr-1/rooms/podcast?user_id=tim", json={"name": ""}).status_code == 503


def test_only_a_signed_in_user_who_was_invited_joins(client: TestClient) -> None:
    assert client.post("/deep-research/runs/dr-1/guests?user_id=tim", json={"email": "nope"}).status_code == 422
    meta = client.post("/deep-research/runs/dr-1/guests?user_id=tim", json={"email": "Dana@Example.com ", "invited_by": "Tim"})
    assert meta.json()["guests"] == ["dana@example.com"]

    _sign_in("other@example.com")
    assert client.get("/deep-research/invitations").json() == {"invitations": []}
    assert client.post("/deep-research/invitations/dr-1/rooms/round_table", json={"name": "Eve"}).status_code == 404
    _sign_in("", guest=True)
    assert client.get("/deep-research/invitations").status_code == 401

    _sign_in("dana@example.com")
    assert client.get("/deep-research/invitations").json() == {"invitations": [
        {"session_id": "dr-1", "owner": "tim", "invited_by": "Tim", "title": "Tides",
         "rooms": ["screening", "round_table"]}]}
    answer = client.post("/deep-research/invitations/dr-1/rooms/round_table", json={"name": "Dana"})
    claims = api.TokenVerifier("key", SECRET).verify(answer.json()["token"])
    assert (claims.identity, claims.name, claims.video and claims.video.room) == ("u2", "Dana", "dr-1-round_table")

    assert client.delete("/deep-research/runs/dr-1/guests/dana@example.com?user_id=tim").json()["guests"] == []
    assert client.get("/deep-research/invitations").json() == {"invitations": []}


def test_every_provider_has_a_room_model() -> None:
    from agent.api.core.panel_agent import PROVIDERS

    assert set(rooms._MODELS) == set(PROVIDERS)
