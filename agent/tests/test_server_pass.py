"""Oubli's pass on the server (core/server_pass.py): every route and WebSocket from outside the server needs it."""

from fastapi import APIRouter, Depends, FastAPI, WebSocket
from fastapi.testclient import TestClient
import pytest
from starlette.websockets import WebSocketDisconnect

from agent.api.core.server_pass import require_pass

router = APIRouter()


@router.get("/ask")
async def ask() -> dict[str, bool]:
    return {"ok": True}


@router.get("/connections/callback")
async def callback() -> dict[str, bool]:
    return {"ok": True}


@router.websocket("/bidi")
async def bidi(websocket: WebSocket) -> None:
    await websocket.accept()
    await websocket.send_text("ready")
    await websocket.close()


app = FastAPI(dependencies=[Depends(require_pass)])
app.include_router(router)
OUTSIDE = {"x-forwarded-proto": "https"}


@pytest.fixture(autouse=True)
def server(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REN_HUB_TOKEN", "pass")


def test_calls_from_outside_need_the_pass() -> None:
    client = TestClient(app)
    assert client.get("/ask", headers=OUTSIDE).status_code == 401
    assert client.get("/ask", headers={**OUTSIDE, "X-Ren-Token": "wrong"}).status_code == 401
    assert client.get("/ask", headers={**OUTSIDE, "X-Ren-Token": "pass"}).status_code == 200
    assert client.get("/ask", headers={**OUTSIDE, "X-Call-Token": "pass"}).status_code == 200
    assert client.get("/ask", headers=OUTSIDE, cookies={"ren_token": "pass"}).status_code == 200
    assert client.get("/connections/callback", headers=OUTSIDE).status_code == 200


def test_calls_from_inside_the_server_need_none(monkeypatch: pytest.MonkeyPatch) -> None:
    assert TestClient(app).get("/ask").status_code == 200
    monkeypatch.delenv("REN_HUB_TOKEN")
    assert TestClient(app).get("/ask", headers=OUTSIDE).status_code == 200


def test_a_websocket_needs_the_pass() -> None:
    client = TestClient(app)
    with pytest.raises(WebSocketDisconnect) as refused:
        with client.websocket_connect("/bidi", headers=OUTSIDE):
            pass
    assert refused.value.code == 1008
    with client.websocket_connect("/bidi", headers=OUTSIDE, cookies={"ren_token": "pass"}) as socket:
        assert socket.receive_text() == "ready"
