"""Oubli's pass on the server: what the phone, Oubli desktop and Telnyx show on every call to Oubli.

Oubli checks it itself, on every route and WebSocket, as FastAPI's global dependency
(https://fastapi.tiangolo.com/tutorial/dependencies/global-dependencies/; a WebSocket is refused with
``WebSocketException``, https://fastapi.tiangolo.com/advanced/websockets/#using-depends-and-others). The pass comes as
``X-Ren-Token`` (the phone app's own calls, Oubli desktop's main process), ``X-Call-Token`` (Telnyx, whose TeXML puts it
in the URL, which the server's proxy moves into this header so no log keeps it) or the cookie ``ren_token``, which
both apps set natively for their pages, so a page's calls (``credentials: "include"``), WebSockets and iframes carry
it. Calls from inside the server (on loopback, without the proxy's ``X-Forwarded-Proto``) and Oubli desktop's own
backend (no ``REN_HUB_TOKEN``) need none.
"""

from __future__ import annotations

import hmac

from fastapi import HTTPException, WebSocketException, status
from starlette.requests import HTTPConnection

from agent.api.core.ren_mcp import hub_token

LOOPBACK = ("127.0.0.1", "::1", "localhost", "testclient")
#: The providers' OAuth return and Oubli's Client ID Metadata Document: public by design, they carry no pass.
PUBLIC = ("/connections/callback", "/connections/client.json")


def pass_ok(conn: HTTPConnection) -> bool:
    expected = hub_token()
    inside = conn.client is not None and conn.client.host in LOOPBACK and "x-forwarded-proto" not in conn.headers
    if not expected or inside or conn.url.path in PUBLIC:
        return True
    sent = conn.headers.get("x-ren-token") or conn.headers.get("x-call-token") or conn.cookies.get("ren_token") or ""
    return hmac.compare_digest(sent.encode(), expected.encode())


async def require_pass(conn: HTTPConnection) -> None:
    if pass_ok(conn):
        return
    if conn.scope["type"] == "websocket":
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Oubli's pass is missing or wrong")
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Oubli's pass is missing or wrong")
