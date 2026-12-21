"""Focused unit tests for Wave 3A Fixer 4 changes (Telnyx auth/texts/RTP, Live Interactions, single mcp_router, takeover, copy allowlist, binary PCM)."""

from __future__ import annotations

import asyncio
import base64
import json
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI, HTTPException, WebSocketDisconnect
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
from starlette.requests import Request
from strands.bidi.types import AudioDelta
from strands.bidi.types.events import BidiAudioDeltaEvent, BidiAudioStopEvent, BidiBargeInEvent
from strands.types.exceptions import ModelThrottledException
from strands.types.tools import ToolResultBlock

from agent.api.core import config as app_config
from agent.api.core import telnyx_auth, telnyx_texts
from agent.api.core.live_interactions import GeminiLiveInteractionsModel
from agent.api.core.live_io import LiveSocketInput, TeachingObserveInput
from agent.api.core.live_takeover import pending_work
from agent.api.core.live_tools import build_live_tools
from agent.api.core.teaching_journal import create_copy_tool
from agent.api.endpoints import bidi, telnyx_webhooks


def _ed25519_keypair() -> tuple[Ed25519PrivateKey, str]:
    priv = Ed25519PrivateKey.generate()
    pub_raw = priv.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return priv, base64.b64encode(pub_raw).decode("ascii")


def _sign(priv: Ed25519PrivateKey, timestamp: str, raw_body: bytes) -> str:
    return base64.b64encode(priv.sign(timestamp.encode("ascii") + b"|" + raw_body)).decode("ascii")


def _make_request(
    *,
    headers: dict[str, str] | None = None,
    client_host: str = "203.0.113.10",
    body: bytes = b"",
) -> Request:
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/webhooks/telnyx/messages",
        "headers": [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in (headers or {}).items()],
        "client": (client_host, 12345),
        "query_string": b"",
    }

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": body, "more_body": False}

    return Request(scope, receive)


# ─── telnyx_auth ─────────────────────────────────────────────────────────────


def test_telnyx_webhook_ed25519_verification(monkeypatch: pytest.MonkeyPatch) -> None:
    priv, pub_b64 = _ed25519_keypair()
    monkeypatch.setattr(app_config, "TELNYX_PUBLIC_KEY", pub_b64, raising=False)
    body = b'{"data":{"event_type":"message.received","payload":{"id":"m1"}}}'
    ts = str(int(time.time()))
    sig = _sign(priv, ts, body)

    # Valid signature passes
    telnyx_auth.verify_telnyx_webhook(
        _make_request(headers={"telnyx-signature-ed25519": sig, "telnyx-timestamp": ts}, body=body),
        body,
    )
    # Missing headers -> 401
    with pytest.raises(HTTPException) as exc:
        telnyx_auth.verify_telnyx_webhook(_make_request(body=body), body)
    assert exc.value.status_code == 401

    # Tampered body -> 401
    with pytest.raises(HTTPException) as exc:
        telnyx_auth.verify_telnyx_webhook(
            _make_request(headers={"telnyx-signature-ed25519": sig, "telnyx-timestamp": ts}, body=body),
            body + b" ",
        )
    assert exc.value.status_code == 401

    # Stale timestamp -> 401
    stale_ts = str(int(time.time()) - 301)
    stale_sig = _sign(priv, stale_ts, body)
    with pytest.raises(HTTPException) as exc:
        telnyx_auth.verify_telnyx_webhook(
            _make_request(headers={"telnyx-signature-ed25519": stale_sig, "telnyx-timestamp": stale_ts}, body=body),
            body,
        )
    assert exc.value.status_code == 401


def test_telnyx_webhook_fallback_when_key_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_config, "TELNYX_PUBLIC_KEY", "", raising=False)
    monkeypatch.setenv("REN_HUB_TOKEN", "secret-pass")

    # External without pass -> 401
    with pytest.raises(HTTPException) as exc:
        telnyx_auth.verify_telnyx_webhook(_make_request(client_host="203.0.113.10"), b"x")
    assert exc.value.status_code == 401

    # External with X-Call-Token -> ok
    telnyx_auth.verify_telnyx_webhook(
        _make_request(headers={"x-call-token": "secret-pass"}, client_host="203.0.113.10"), b"x"
    )
    # Direct loopback -> ok
    telnyx_auth.verify_telnyx_webhook(_make_request(client_host="127.0.0.1"), b"x")


def test_stream_token_is_single_use_and_expires(monkeypatch: pytest.MonkeyPatch) -> None:
    telnyx_auth._stream_tokens.clear()
    token = telnyx_auth.mint_stream_token(ttl_seconds=60.0)
    assert telnyx_auth.consume_stream_token(token) is True
    assert telnyx_auth.consume_stream_token(token) is False
    assert telnyx_auth.consume_stream_token(None) is False

    # Simulated expiry
    expired = telnyx_auth.mint_stream_token(ttl_seconds=1.0)
    telnyx_auth._stream_tokens[expired] = time.monotonic() - 1.0
    assert telnyx_auth.consume_stream_token(expired) is False


# ─── telnyx_texts & webhook endpoint ─────────────────────────────────────────


@pytest.mark.asyncio
async def test_telnyx_texts_idempotent_and_webhook_endpoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    priv, pub_b64 = _ed25519_keypair()
    monkeypatch.setattr(app_config, "SESSION_STORAGE_DIR", tmp_path)
    monkeypatch.setattr(app_config, "TELNYX_PUBLIC_KEY", pub_b64, raising=False)

    payload = {
        "data": {
            "event_type": "message.received",
            "occurred_at": "2026-12-19T20:00:00Z",
            "payload": {
                "id": "msg-123",
                "direction": "inbound",
                "from": {"phone_number": "+15551234567"},
                "to": [{"phone_number": "+17608769757"}],
                "text": "Hello Ren",
                "received_at": "2026-12-19T20:00:00Z",
            },
        }
    }
    raw_body = json.dumps(payload, indent=2).encode("utf-8")
    ts = str(int(time.time()))
    sig = _sign(priv, ts, raw_body)

    app = FastAPI()
    app.include_router(telnyx_webhooks.router)
    client = TestClient(app)

    bad = client.post("/webhooks/telnyx/messages", content=raw_body, headers={"content-type": "application/json"})
    assert bad.status_code == 401

    first = client.post(
        "/webhooks/telnyx/messages",
        content=raw_body,
        headers={"content-type": "application/json", "telnyx-signature-ed25519": sig, "telnyx-timestamp": ts},
    )
    second = client.post(
        "/webhooks/telnyx/messages",
        content=raw_body,
        headers={"content-type": "application/json", "telnyx-signature-ed25519": sig, "telnyx-timestamp": ts},
    )
    assert first.status_code == 200 and first.json() == {"ok": True}
    assert second.status_code == 200 and second.json() == {"ok": True}

    result = await telnyx_texts.number_texts._tool_func(limit=10, since="2026-12-19T19:00:00Z")
    assert result["count"] == 1
    assert result["messages"][0]["telnyx_message_id"] == "msg-123"
    assert result["messages"][0]["text"] == "Hello Ren"
    assert result["messages"][0]["from_number"] == "+15551234567"
    assert result["messages"][0]["to_number"] == "+17608769757"

    later = await telnyx_texts.number_texts._tool_func(limit=10, since="2026-12-20T00:00:00Z")
    assert later["count"] == 0


# ─── live_interactions ───────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_live_interactions_429_without_private_import() -> None:
    class Fake429(Exception):
        status_code = 429

    class FailingInteractions:
        def __init__(self, error: Exception) -> None:
            self._error = error

        async def create(self, **_: Any) -> Any:
            raise self._error

    for err in (Fake429("quota"), genai_errors.APIError(429, {"error": {"message": "limit"}})):
        model = GeminiLiveInteractionsModel(model_id="gemini-live-1", voice="Kore", client_args={"api_key": "x"})
        model._client = SimpleNamespace(aio=SimpleNamespace(interactions=FailingInteractions(err)))  # type: ignore[assignment]
        with pytest.raises(ModelThrottledException):
            await model.start()


def test_live_interactions_multimodal_function_result_and_missing_id() -> None:
    model = GeminiLiveInteractionsModel(model_id="gemini-live-1", voice="Kore", client_args={"api_key": "x"})
    # Missing tool_use_id after reconnect does not raise KeyError.
    text_block = ToolResultBlock(tool_use_id="reconnected-1", status="success", content=[{"text": "ok"}])
    res = model._function_result(text_block)
    assert res == {
        "event_type": "function_result",
        "call_id": "reconnected-1",
        "name": "",
        "is_error": False,
        "result": {"text": "ok"},
    }

    model._tool_names["mm-1"] = "view_media"
    mm_block = ToolResultBlock(
        tool_use_id="mm-1",
        status="success",
        content=[
            {"text": "seen"},
            {"image": {"format": "jpg", "source": {"bytes": b"\xff\xd8"}}},
            {"document": {"format": "pdf", "source": {"bytes": b"%PDF"}}},
            {"video": {"format": "mp4", "source": {"bytes": b"vid"}}},
            {"audio": {"format": "wav", "source": {"bytes": b"aud"}}},
            {"mystery": {"k": 1}},  # type: ignore[list-item]
        ],
    )
    mm = model._function_result(mm_block)
    assert mm["name"] == "view_media"
    assert mm["result"] == [
        {"type": "text", "text": "seen"},
        {"type": "image", "mime_type": "image/jpeg", "data": base64.b64encode(b"\xff\xd8").decode("ascii")},
        {"type": "document", "mime_type": "application/pdf", "data": base64.b64encode(b"%PDF").decode("ascii")},
        {"type": "video", "mime_type": "video/mp4", "data": base64.b64encode(b"vid").decode("ascii")},
        {"type": "audio", "mime_type": "audio/wav", "data": base64.b64encode(b"aud").decode("ascii")},
        {"type": "text", "text": '{"mystery": {"k": 1}}'},
    ]


@pytest.mark.asyncio
async def test_live_interactions_close_cancels_and_awaits_keepalive() -> None:
    model = GeminiLiveInteractionsModel(model_id="gemini-live-duplex-1", voice="Kore", client_args={"api_key": "x"})
    cancelled = False

    async def keepalive() -> None:
        nonlocal cancelled
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            cancelled = True
            raise

    model._keepalive = asyncio.create_task(keepalive())
    await asyncio.sleep(0)
    await model._close(end=False)
    assert cancelled is True
    assert model._keepalive is None


# ─── single mcp_router ───────────────────────────────────────────────────────


def test_single_mcp_router_merges_extra_routed_servers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REN_HUB_URL", "")
    tools = build_live_tools(
        "router-test-user",
        "panel",
        extra_routed_servers={"computer": {"url": "https://example.invalid/mcp", "headers": {"Authorization": "Bearer x"}}},
    )
    routers = [t for t in tools if t.tool_name == "mcp_router"]
    assert len(routers) == 1
    assert "computer" in routers[0].tool_spec["description"]


# ─── live_takeover ───────────────────────────────────────────────────────────


def test_pending_work_ignores_plain_user_speech_and_terminal_tools() -> None:
    assert pending_work([]) is False
    assert pending_work([{"role": "user", "content": [{"text": "hello"}]}]) is False
    assert pending_work([
        {"role": "user", "content": [{"text": "hi"}], "metadata": {"custom": {"bidi": {"kind": "transcript"}}}}
    ]) is False
    assert pending_work([
        {"role": "assistant", "content": [{"toolUse": {"toolUseId": "end-1", "name": "end_conversation", "input": {}}}]}
    ]) is False
    assert pending_work([
        {"role": "assistant", "content": [{"toolUse": {"toolUseId": "end-2", "name": "finish_observation", "input": {}}}]},
        {"role": "user", "content": [{"toolResult": {"toolUseId": "end-2", "status": "success", "content": [{"text": "done"}]}}],
         "metadata": {"custom": {"bidi": {"kind": "tool_result"}}}},
    ]) is False
    assert pending_work([
        {"role": "assistant", "content": [{"toolUse": {"toolUseId": "w1", "name": "shell", "input": {}}}]}
    ]) is True
    assert pending_work([
        {"role": "user", "content": [{"toolResult": {"toolUseId": "w1", "status": "success", "content": [{"text": "ok"}]}}],
         "metadata": {"custom": {"bidi": {"kind": "tool_dispatch"}}}}
    ]) is True
    assert pending_work([
        {"role": "assistant", "content": [{"text": "Let me"}], "metadata": {"custom": {"bidi": {"status": "pending"}}}}
    ]) is False


# ─── copy_into_lesson allowlist ──────────────────────────────────────────────


@pytest.mark.asyncio
async def test_copy_into_lesson_enforces_allowed_roots_symlinks_and_denied_names(tmp_path: Path) -> None:
    allowed = tmp_path / "skills"
    allowed.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    workspace = tmp_path / "lesson"
    workspace.mkdir()

    ok_file = allowed / "good.md"
    ok_file.write_text("ok")
    env_file = allowed / ".env"
    env_file.write_text("SECRET=1")
    git_dir = allowed / ".git"
    git_dir.mkdir()
    git_file = git_dir / "config"
    git_file.write_text("git")
    outside_file = outside / "secret.txt"
    outside_file.write_text("nope")
    symlink_escape = allowed / "escape.md"
    symlink_escape.symlink_to(outside_file)

    copy = create_copy_tool(workspace, allowed_roots=[allowed])._tool_func

    assert (await copy(source_path=str(ok_file), destination="good.md"))["status"] == "success"
    for bad in (outside_file, symlink_escape, env_file, git_file):
        with pytest.raises(ValueError):
            await copy(source_path=str(bad), destination=f"bad-{bad.name}")


# ─── Telnyx TeXML & RTP pacing ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_call_rtp_pacer_chunks_pads_clears_and_stops() -> None:
    sent: list[dict[str, Any]] = []

    class FakeSocket:
        async def send_json(self, payload: dict[str, Any]) -> None:
            sent.append(payload)

    call = bidi.Call(FakeSocket(), "PCMU", stream_id="stream-1")  # type: ignore[arg-type]
    await call.start(None)
    # 200 samples @ 8 kHz (600 samples @ 24 kHz) -> 1 full 160-byte chunk + 40-byte remainder.
    await call(BidiAudioDeltaEvent(audio=base64.b64encode(b"\x00\x00" * 600).decode(), format="pcm", sample_rate=24000, channels=1, content_id="a"))
    await call(BidiAudioStopEvent(content_id="a"))
    await asyncio.sleep(0.08)
    assert len(sent) == 2
    for frame in sent:
        assert frame["event"] == "media"
        assert frame["stream_id"] == "stream-1"
        assert len(base64.b64decode(frame["media"]["payload"])) == 160
    # Second chunk tail padded with PCMU silence byte 0xFF.
    assert base64.b64decode(sent[1]["media"]["payload"])[-1] == 0xFF

    await call(BidiBargeInEvent())
    assert sent[-1] == {"event": "clear", "stream_id": "stream-1"}
    await call.stop()


def test_call_answer_and_stream_token_auth(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_config, "TELNYX_PUBLIC_KEY", "", raising=False)
    monkeypatch.setenv("REN_HUB_TOKEN", "hub-secret")
    monkeypatch.setattr(bidi, "create_live_agent", lambda *a, **kw: (SimpleNamespace(messages=[], tool_registry=SimpleNamespace(cleanup=lambda: None), run=lambda **_: asyncio.sleep(0)), "browser"))
    monkeypatch.setattr(bidi, "live_model", lambda *a, **kw: None)

    async def empty_index(_uid: str) -> str:
        return ""

    monkeypatch.setattr(bidi, "index_block", empty_index)

    app = FastAPI()
    app.include_router(bidi.router)
    client = TestClient(app)

    resp = client.post("/call/answer?direction=inbound", headers={"X-Call-Token": "hub-secret"})
    assert resp.status_code == 200
    assert 'bidirectionalSamplingRate="8000"' in resp.text
    assert '<Parameter name="stream_token" value="' in resp.text
    assert "hub-secret" not in resp.text

    # Extract minted token and test unauthorized external WS rejection.
    token = resp.text.split('<Parameter name="stream_token" value="', 1)[1].split('"', 1)[0]
    start_bad = {"event": "start", "stream_id": "s1", "start": {"from": "+1555", "to": "+1760", "media_format": {"encoding": "PCMU"}, "custom_parameters": {"stream_token": "wrong"}}}
    with client.websocket_connect("/call/stream", headers={"x-forwarded-for": "203.0.113.10"}) as ws:
        ws.send_json(start_bad)
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_text()
        assert exc.value.code == 1008

    # Consume token once; replay must be rejected.
    assert telnyx_auth.consume_stream_token(token) is True
    assert telnyx_auth.consume_stream_token(token) is False


@pytest.mark.asyncio
async def test_binary_pcm_accepted_on_live_and_teaching_inputs() -> None:
    pcm = b"\x01\x00\x02\x00" * 800  # 3200 bytes (100 ms @ 16 kHz PCM16)

    class RawSocket:
        def __init__(self, messages: list[dict[str, Any]]) -> None:
            self._messages = list(messages)
            self.sent: list[dict[str, Any]] = []

        async def receive(self) -> dict[str, Any]:
            return self._messages.pop(0)

        async def send_text(self, text: str) -> None:
            self.sent.append(json.loads(text))

    live_ws = RawSocket([
        {"type": "websocket.receive", "bytes": pcm},
        {"type": "websocket.receive", "bytes": b"\x01\x02\x03"},  # odd length -> warning
        {"type": "websocket.receive", "text": json.dumps({"audio_delta": {"source": {"bytes": "AAA="}}})},
    ])
    live_in = LiveSocketInput(live_ws)  # type: ignore[arg-type]
    assert await live_in() == AudioDelta(format="pcm", source={"bytes": pcm})
    assert await live_in() == AudioDelta(format="pcm", source={"bytes": b"\x00\x00"})
    assert live_ws.sent == [{
        "type": "warning",
        "code": "unsupported_video",
        "message": "Binary video is not supported. Reload the app to share JPEG frames; voice can continue.",
    }]

    teach_ws = RawSocket([
        {"type": "websocket.receive", "bytes": b"\x1a\x45\xdf\xa3" + b"\x00" * 10},  # WebM header -> warning
        {"type": "websocket.receive", "bytes": pcm},
        {"type": "websocket.receive", "text": json.dumps({"type": "audio", "data": "AAA="})},
    ])
    teach_in = TeachingObserveInput(teach_ws)  # type: ignore[arg-type]
    assert await teach_in() == AudioDelta(format="pcm", source={"bytes": pcm})
    assert await teach_in() == AudioDelta(format="pcm", source={"bytes": b"\x00\x00"})
    assert teach_in.counts["audio"] == 2
    assert len(teach_ws.sent) == 1 and teach_ws.sent[0]["code"] == "unsupported_video"
