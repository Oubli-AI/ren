"""Ren's pass on the server: what the phone, ren desktop and Telnyx show on every call to Ren.

Ren checks it itself, on every route and WebSocket, as FastAPI's global dependency
(https://fastapi.tiangolo.com/tutorial/dependencies/global-dependencies/; a WebSocket is refused with
``WebSocketException``, https://fastapi.tiangolo.com/advanced/websockets/#using-depends-and-others). The pass comes as
``X-Ren-Token`` (the phone app's own calls, ren desktop's main process), ``X-Call-Token`` (Telnyx, whose TeXML puts it
in the URL, which the server's proxy moves into this header so no log keeps it) or the cookie ``ren_token``, which
both apps set natively for their pages, so a page's calls (``credentials: "include"``), WebSockets and iframes carry
it. Calls from inside the server (on loopback, without the proxy's ``X-Forwarded-Proto``) and ren desktop's own
backend (no ``REN_HUB_TOKEN``) need none.
"""

from __future__ import annotations

import hmac
import json
from collections.abc import Callable

from fastapi import HTTPException, WebSocketException, status
from starlette.requests import HTTPConnection
from starlette.types import ASGIApp, Receive, Scope, Send

from agent.api.core.ren_mcp import hub_token

LOOPBACK = ("127.0.0.1", "::1", "localhost", "testclient")
#: The providers' OAuth return, Ren's Client ID Metadata Document, and Telnyx webhooks: public by design, they carry no pass.
PUBLIC = (
    "/connections/callback",
    "/connections/client.json",
    "/call/answer",
    "/call/stream",
    "/webhooks/telnyx/messages",
)


def is_direct_loopback(conn: HTTPConnection) -> bool:
    return (
        conn.client is not None
        and conn.client.host in LOOPBACK
        and "x-forwarded-proto" not in conn.headers
        and "x-forwarded-for" not in conn.headers
    )


def has_valid_pass(conn: HTTPConnection, *, allow_call_token: bool = True) -> bool:
    expected = hub_token()
    if not expected:
        return False
    sent = (
        conn.headers.get("x-ren-token")
        or (conn.headers.get("x-call-token") if allow_call_token else None)
        or conn.cookies.get("ren_token")
        or ""
    )
    return bool(sent) and hmac.compare_digest(sent.encode(), expected.encode())


def pass_ok(conn: HTTPConnection) -> bool:
    expected = hub_token()
    if not expected or is_direct_loopback(conn) or conn.url.path in PUBLIC:
        return True
    return has_valid_pass(conn, allow_call_token=True)


async def require_pass(conn: HTTPConnection) -> None:
    if pass_ok(conn):
        return
    if conn.scope["type"] == "websocket":
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Ren's pass is missing or wrong")
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Ren's pass is missing or wrong")


def require_loopback_or_pass(surface: str = "this") -> Callable[[HTTPConnection], None]:
    detail = f"{surface} is a loopback-only surface"

    def _guard(conn: HTTPConnection) -> None:
        if is_direct_loopback(conn) or has_valid_pass(conn, allow_call_token=False):
            return
        if conn.scope["type"] == "websocket":
            raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason=detail)
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail)

    return _guard


def wrap_with_pass_guard(asgi_app: ASGIApp) -> ASGIApp:
    """Thin pure-ASGI guard for mounted sub-apps (which bypass FastAPI's global dependencies)."""
    detail = "Ren's pass is missing or wrong"
    body = json.dumps({"detail": detail}).encode()
    headers = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(body)).encode()),
    ]

    async def _guarded(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket") and not pass_ok(HTTPConnection(scope)):
            if scope["type"] == "websocket":
                await send({"type": "websocket.close", "code": status.WS_1008_POLICY_VIOLATION, "reason": detail})
                return
            await send({"type": "http.response.start", "status": status.HTTP_401_UNAUTHORIZED, "headers": headers})
            await send({"type": "http.response.body", "body": body})
            return
        await asgi_app(scope, receive, send)

    return _guarded
