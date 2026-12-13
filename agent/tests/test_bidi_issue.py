"""An issue's Live agent gets the issue's own tools and instructions, with the caller's verified project access."""

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI, WebSocket
from fastapi.testclient import TestClient

from agent.api.core import config, live_io, projects
from agent.api.core.projects import ProjectIdentity
from agent.api.endpoints import bidi

ISSUE = {"id": "11111111-1111-1111-1111-111111111111", "project_id": "22222222-2222-2222-2222-222222222222"}


class FakeLive:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []
        self.tool_names: list[str] = []
        self.tool_registry = SimpleNamespace(cleanup=lambda: None)

    async def run(self, *, inputs: Any, outputs: Any) -> None:
        return None


@pytest.fixture
def live(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    built: list[dict[str, Any]] = []

    def create(*args: Any, **kwargs: Any) -> tuple[FakeLive, str]:
        built.append(kwargs)
        return FakeLive(), "browser"

    async def nothing(*args: Any) -> str:
        return ""

    async def identity(authorization: str, capability: str) -> ProjectIdentity:
        assert authorization == "Bearer jwt"
        return ProjectIdentity("user-1", "jwt", "https://supabase.test", "anon")

    async def issue(self: projects.ProjectService, issue_id: str) -> dict[str, Any]:
        assert issue_id == ISSUE["id"]
        return dict(ISSUE)

    monkeypatch.setattr(bidi, "create_live_agent", create)
    monkeypatch.setattr(bidi, "local_origin", lambda websocket: True)
    monkeypatch.setattr(bidi, "index_block", nothing)
    monkeypatch.setattr(bidi, "close_live_music", nothing)
    monkeypatch.setattr(bidi, "live_id_of", lambda agent: "live-1")
    monkeypatch.setattr(bidi, "live_model", lambda model, voice: None)
    monkeypatch.setattr(projects, "credential_identity", identity)
    monkeypatch.setattr(projects.ProjectService, "issue", issue)
    return built


def connect(user_id: str) -> TestClient:
    app = FastAPI()
    app.include_router(bidi.router)
    return TestClient(app).websocket_connect(f"/bidi?agent_scope=issue:{ISSUE['id']}&user_id={user_id}")


def test_live_in_an_issue_gets_the_issue_tools_and_instructions(live: list[dict[str, Any]]) -> None:
    with connect("user-1") as socket:
        socket.send_json({"type": "auth", "token": "jwt"})
        socket.send_json({"type": "context", "context": {}})
        assert socket.receive_json()["type"] == "ready"
    names = {tool.tool_name for tool in live[0]["extra_tools"]}
    assert {"read_issue", "update_issue", "create_child", "link_issue", "read_comments", "add_comment"} <= names
    assert f"Your issue ID is {ISSUE['id']}." in live[0]["context"]


def test_live_in_an_issue_refuses_another_users_credential(live: list[dict[str, Any]]) -> None:
    with connect("someone-else") as socket:
        socket.send_json({"type": "auth", "token": "jwt"})
        socket.send_json({"type": "context", "context": {}})
        frame = socket.receive_json()
    assert frame["type"] == "error"
    assert not live


def test_live_outside_an_issue_has_no_issue_tools(monkeypatch: pytest.MonkeyPatch, live: list[dict[str, Any]]) -> None:
    app = FastAPI()
    app.include_router(bidi.router)
    with TestClient(app).websocket_connect("/bidi") as socket:
        socket.send_json({"type": "context", "context": {}})
        assert socket.receive_json()["type"] == "ready"
    assert list(live[0]["extra_tools"]) == []


def socket_from(origin: str) -> WebSocket:
    async def receive() -> dict[str, Any]:
        return {"type": "websocket.connect"}

    async def send(message: dict[str, Any]) -> None:
        return None

    return WebSocket({"type": "websocket", "headers": [(b"origin", origin.encode())]}, receive, send)


def test_the_deployments_page_origin_may_open_live(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "CORS_ORIGINS", ["https://appassets.androidplatform.net"])
    assert live_io.local_origin(socket_from("https://appassets.androidplatform.net"))
    assert not live_io.local_origin(socket_from("https://example.com"))
