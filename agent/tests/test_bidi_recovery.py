"""The Live socket starts a fresh BidiAgent when a run fails, carrying the conversation."""

from types import SimpleNamespace
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.api.core.failure_note import describe
from agent.api.endpoints import bidi


class FakeLive:
    def __init__(self, messages: list[dict[str, Any]] | None, fails: bool) -> None:
        self.messages = list(messages or [])
        self.fails = fails
        self.tool_names: list[str] = []
        self.tool_registry = SimpleNamespace(cleanup=lambda: None)

    async def run(self, *, inputs: Any, outputs: Any) -> None:
        self.messages.append({"role": "user", "content": [{"text": "hello"}]})
        if self.fails:
            raise RuntimeError("Live provider error")


def test_a_failed_live_run_continues_on_a_fresh_agent_with_the_conversation(monkeypatch) -> None:
    built: list[tuple[FakeLive, dict[str, Any]]] = []

    def create(*args: Any, **kwargs: Any) -> tuple[FakeLive, str]:
        agent = FakeLive(kwargs.get("messages"), fails=not built)
        built.append((agent, kwargs))
        return agent, "browser"

    async def nothing(*args: Any) -> str:
        return ""

    monkeypatch.setattr(bidi, "create_live_agent", create)
    monkeypatch.setattr(bidi, "local_origin", lambda websocket: True)
    monkeypatch.setattr(bidi, "index_block", nothing)
    monkeypatch.setattr(bidi, "close_live_music", nothing)
    monkeypatch.setattr(bidi, "live_id_of", lambda agent: "live-1")
    monkeypatch.setattr(bidi, "live_model", lambda model, voice: None)
    app = FastAPI()
    app.include_router(bidi.router)
    with TestClient(app).websocket_connect("/bidi") as socket:
        socket.send_json({"type": "context", "context": {}})
        assert socket.receive_json()["type"] == "ready"
    assert len(built) == 2
    # No thread, so nothing was saved: the fresh agent gets the failed one's conversation as messages.
    assert built[1][1]["messages"] == [{"role": "user", "content": [{"text": "hello"}]}]
    assert built[1][0].messages[-1] == {"role": "user", "content": [{"text": "hello"}]}
    # A BidiAgent takes no plugins: the fresh one reads why the last one stopped in its system prompt.
    assert built[1][1]["context"].endswith(describe(RuntimeError("Live provider error")))


def test_a_failed_start_closes_with_its_reason_in_the_close_frame(monkeypatch) -> None:
    from starlette.websockets import WebSocketDisconnect

    def create(*args: Any, **kwargs: Any) -> tuple[FakeLive, str]:
        raise ValueError("Failed to load tool <MCPClient>: " + "x" * 200)

    async def nothing(*args: Any) -> str:
        return ""

    monkeypatch.setattr(bidi, "create_live_agent", create)
    monkeypatch.setattr(bidi, "local_origin", lambda websocket: True)
    monkeypatch.setattr(bidi, "index_block", nothing)
    monkeypatch.setattr(bidi, "live_model", lambda model, voice: None)
    app = FastAPI()
    app.include_router(bidi.router)
    with TestClient(app).websocket_connect("/bidi") as socket:
        socket.send_json({"type": "context", "context": {}})
        assert socket.receive_json()["code"] == "live_failed"
        try:
            socket.receive_json()
        except WebSocketDisconnect as closed:
            assert closed.code == 1011
            assert closed.reason.startswith("Failed to load tool <MCPClient>: ")
            assert len(closed.reason.encode()) == 123


def test_every_live_session_can_choose_what_the_matrix_shows(monkeypatch) -> None:
    built: list[dict[str, Any]] = []

    def create(*args: Any, **kwargs: Any) -> tuple[FakeLive, str]:
        built.append(kwargs)
        return FakeLive(None, fails=False), "browser"

    async def nothing(*args: Any) -> str:
        return ""

    monkeypatch.setattr(bidi, "create_live_agent", create)
    monkeypatch.setattr(bidi, "local_origin", lambda websocket: True)
    monkeypatch.setattr(bidi, "index_block", nothing)
    monkeypatch.setattr(bidi, "close_live_music", nothing)
    monkeypatch.setattr(bidi, "live_id_of", lambda agent: "live-1")
    monkeypatch.setattr(bidi, "live_model", lambda model, voice: None)
    app = FastAPI()
    app.include_router(bidi.router)
    with TestClient(app).websocket_connect("/bidi") as socket:
        socket.send_json({"type": "context", "context": {}})
        assert socket.receive_json()["type"] == "ready"
    assert bidi.matrix_show in built[0]["extra_tools"]
    assert bidi.matrix_show.tool_spec["inputSchema"]["json"]["required"] == ["preset"]
