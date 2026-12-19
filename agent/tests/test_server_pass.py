"""Oubli's pass on the server (core/server_pass.py): every route and WebSocket from outside the server needs it."""

from fastapi import APIRouter, Depends, FastAPI, WebSocket
from fastapi.testclient import TestClient
import pytest
from starlette.websockets import WebSocketDisconnect

from agent.api.core.server_pass import is_direct_loopback, require_loopback_or_pass, require_pass, wrap_with_pass_guard

router = APIRouter()


@router.get("/ask")
async def ask() -> dict[str, bool]:
    return {"ok": True}


@router.get("/connections/callback")
async def callback() -> dict[str, bool]:
    return {"ok": True}


@router.get("/call/answer")
async def call_answer() -> dict[str, bool]:
    return {"ok": True}


@router.get("/webhooks/telnyx/messages")
async def telnyx_webhook() -> dict[str, bool]:
    return {"ok": True}


@router.websocket("/bidi")
async def bidi(websocket: WebSocket) -> None:
    await websocket.accept()
    await websocket.send_text("ready")
    await websocket.close()


guarded_router = APIRouter(prefix="/surface", dependencies=[Depends(require_loopback_or_pass("surface"))])


@guarded_router.get("/ping")
async def surface_ping() -> dict[str, bool]:
    return {"ok": True}


sub_app = FastAPI()


@sub_app.get("/tool")
async def sub_tool() -> dict[str, bool]:
    return {"ok": True}


@sub_app.websocket("/ws")
async def sub_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    await websocket.send_text("sub-ready")
    await websocket.close()


app = FastAPI(dependencies=[Depends(require_pass)])
app.include_router(router)
app.include_router(guarded_router)
app.mount("/mcp", wrap_with_pass_guard(sub_app))
OUTSIDE = {"x-forwarded-proto": "https"}
NGROK_FF = {"x-forwarded-for": "203.0.113.10"}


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
    assert client.get("/call/answer", headers=OUTSIDE).status_code == 200
    assert client.get("/webhooks/telnyx/messages", headers=OUTSIDE).status_code == 200


def test_forwarded_for_is_rejected_without_pass() -> None:
    client = TestClient(app)
    assert client.get("/ask", headers=NGROK_FF).status_code == 401
    assert client.get("/ask", headers={**NGROK_FF, "X-Ren-Token": "pass"}).status_code == 200


def test_require_loopback_or_pass_rejects_forwarded_and_call_token() -> None:
    client = TestClient(app)
    assert client.get("/surface/ping").status_code == 200
    for headers in (OUTSIDE, NGROK_FF):
        assert client.get("/surface/ping", headers=headers).status_code == 401
    for headers in ({**OUTSIDE, "X-Call-Token": "pass"}, {**NGROK_FF, "X-Call-Token": "pass"}):
        resp = client.get("/surface/ping", headers=headers)
        assert resp.status_code == 403
        assert resp.json()["detail"] == "surface is a loopback-only surface"
    assert client.get("/surface/ping", headers={**OUTSIDE, "X-Ren-Token": "pass"}).status_code == 200
    assert client.get("/surface/ping", headers=OUTSIDE, cookies={"ren_token": "pass"}).status_code == 200
    assert client.get("/surface/ping", headers={**NGROK_FF, "X-Ren-Token": "pass"}).status_code == 200

    # Without the global require_pass dependency, the router guard itself returns 403.
    standalone = FastAPI()
    standalone.include_router(guarded_router)
    sc = TestClient(standalone)
    assert sc.get("/surface/ping").status_code == 200
    for headers in (OUTSIDE, NGROK_FF, {**OUTSIDE, "X-Call-Token": "pass"}):
        resp = sc.get("/surface/ping", headers=headers)
        assert resp.status_code == 403
        assert resp.json()["detail"] == "surface is a loopback-only surface"
    assert sc.get("/surface/ping", headers={**NGROK_FF, "X-Ren-Token": "pass"}).status_code == 200


def test_require_loopback_or_pass_rejects_forwarded_when_token_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("REN_HUB_TOKEN")
    client = TestClient(app)
    assert client.get("/surface/ping").status_code == 200
    assert client.get("/surface/ping", headers=NGROK_FF).status_code == 403


def test_is_direct_loopback_checks_forwarded_headers() -> None:
    from starlette.requests import HTTPConnection

    def make(host: str, headers: list[tuple[bytes, bytes]] = []) -> HTTPConnection:
        return HTTPConnection({"type": "http", "client": (host, 12345), "headers": headers})

    assert is_direct_loopback(make("127.0.0.1")) is True
    assert is_direct_loopback(make("::1")) is True
    assert is_direct_loopback(make("203.0.113.5")) is False
    assert is_direct_loopback(make("127.0.0.1", [(b"x-forwarded-proto", b"https")])) is False
    assert is_direct_loopback(make("127.0.0.1", [(b"x-forwarded-for", b"203.0.113.5")])) is False


def test_wrap_with_pass_guard_protects_mounted_http_and_ws() -> None:
    client = TestClient(app)
    assert client.get("/mcp/tool").status_code == 200
    for headers in (OUTSIDE, NGROK_FF, {**OUTSIDE, "X-Ren-Token": "wrong"}):
        resp = client.get("/mcp/tool", headers=headers)
        assert resp.status_code == 401
        assert resp.json() == {"detail": "Ren's pass is missing or wrong"}
    assert client.get("/mcp/tool", headers={**OUTSIDE, "X-Ren-Token": "pass"}).status_code == 200
    assert client.get("/mcp/tool", headers=NGROK_FF, cookies={"ren_token": "pass"}).status_code == 200

    with pytest.raises(WebSocketDisconnect) as refused:
        with client.websocket_connect("/mcp/ws", headers=NGROK_FF):
            pass
    assert refused.value.code == 1008
    with client.websocket_connect("/mcp/ws", headers=NGROK_FF, cookies={"ren_token": "pass"}) as socket:
        assert socket.receive_text() == "sub-ready"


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
