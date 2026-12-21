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
    monkeypatch.setattr(bidi, "live_model", lambda model, voice, audio=None: None)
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


def test_live_from_the_phone_has_the_phones_tools_and_any_google_voice(live: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch) -> None:
    phone = SimpleNamespace(tool_name="phone")
    monkeypatch.setattr(bidi, "phone_clients", lambda: [phone])
    monkeypatch.setattr(bidi, "phone_prompt_section", lambda staged: "\n\n## Phone")
    app = FastAPI()
    app.include_router(bidi.router)
    with TestClient(app).websocket_connect("/bidi?device=phone&work=~/code&voice=Algieba&user_id=user-1") as socket:
        socket.send_json({"type": "context", "context": {}})
        ready = socket.receive_json()
    assert ready["type"] == "ready" and ready["voice"] == "Algieba"
    assert live[0]["extra_tools"][:2] == [phone, bidi.end_conversation]
    assert "## Phone" in live[0]["context"] and "~/code" in live[0]["context"]


def test_a_call_to_rens_number_is_heard_and_answered_as_telnyx_media() -> None:
    import asyncio
    import audioop
    import base64

    from strands.bidi.types.events import BidiAudioDeltaEvent, BidiBargeInEvent

    silence = base64.b64encode(audioop.lin2ulaw(b"\0\0" * 160, 2)).decode()

    class Socket:
        def __init__(self) -> None:
            self.sent: list[dict[str, Any]] = []

        async def receive_text(self) -> str:
            return '{"event": "media", "media": {"payload": "%s"}}' % silence

        async def send_json(self, frame: dict[str, Any]) -> None:
            self.sent.append(frame)

    async def run() -> Socket:
        socket: Any = Socket()
        heard = await bidi.CallAudio(socket, "PCMU")()
        # 20 ms of 8 kHz call audio arrives as 20 ms at Live's 16 kHz input rate.
        assert heard.source["bytes"] == audioop.ratecv(b"\0\0" * 160, 2, 1, 8000, 16000, None)[0]
        say = bidi.Call(socket, "PCMU", stream_id="stream-1")
        await say.start(None)
        try:
            await say(BidiAudioDeltaEvent(audio=base64.b64encode(b"\0\0" * 480).decode(), format="pcm", sample_rate=24000, channels=1, content_id="a"))
            for _ in range(20):
                if socket.sent:
                    break
                await asyncio.sleep(0.01)
            await say(BidiBargeInEvent())
        finally:
            await say.stop()
        return socket

    socket = asyncio.run(run())
    assert socket.sent[0]["event"] == "media"
    assert socket.sent[0]["stream_id"] == "stream-1"
    assert len(base64.b64decode(socket.sent[0]["media"]["payload"])) == 160
    assert socket.sent[1] == {"event": "clear", "stream_id": "stream-1"}


def test_the_call_texml_streams_to_ren_with_the_token_the_proxy_took_from_the_url(monkeypatch: pytest.MonkeyPatch) -> None:
    import base64
    import re
    import time

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    from agent.api.core import telnyx_auth

    app = FastAPI()
    app.include_router(bidi.router)
    client = TestClient(app)

    # Without TELNYX_PUBLIC_KEY, loopback / X-Call-Token is accepted and static token is stripped from URL.
    monkeypatch.setattr(config, "TELNYX_PUBLIC_KEY", "")
    response = client.post("/call/answer?token=t0k&direction=outbound&purpose=book", headers={"X-Call-Token": "t0k"})
    assert response.status_code == 200, response.text
    texml = response.text
    assert 'url="wss://testserver/call/stream?direction=outbound&amp;purpose=book"' in texml
    assert "token=t0k" not in texml
    match = re.search(r'<Parameter name="stream_token" value="([^"]+)"/>', texml)
    assert match is not None, texml
    assert telnyx_auth.consume_stream_token(match.group(1)) is True
    assert telnyx_auth.consume_stream_token(match.group(1)) is False

    # With TELNYX_PUBLIC_KEY set, Ed25519 signature verification is enforced.
    private_key = Ed25519PrivateKey.generate()
    public_b64 = base64.b64encode(
        private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    ).decode("ascii")
    monkeypatch.setattr(config, "TELNYX_PUBLIC_KEY", public_b64)
    assert client.post("/call/answer?direction=outbound", headers={"X-Call-Token": "t0k"}).status_code == 401

    body = b'{"data":{"event_type":"call.initiated"}}'
    timestamp = str(int(time.time()))
    signature = base64.b64encode(private_key.sign(timestamp.encode("ascii") + b"|" + body)).decode("ascii")
    signed = client.post(
        "/call/answer?token=secret&direction=outbound&purpose=book",
        content=body,
        headers={
            "Content-Type": "application/json",
            "telnyx-timestamp": timestamp,
            "telnyx-signature-ed25519": signature,
        },
    )
    assert signed.status_code == 200, signed.text
    assert "token=secret" not in signed.text
    signed_match = re.search(r'<Parameter name="stream_token" value="([^"]+)"/>', signed.text)
    assert signed_match is not None, signed.text
    assert telnyx_auth.consume_stream_token(signed_match.group(1)) is True
