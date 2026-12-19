"""Panel Live: the documented ``strands.bidi.BidiAgent`` on ``GeminiLiveInteractionsModel`` (``core/live_interactions``),
Google's Live Interactions API as a Strands custom provider. The panel, the phone's voice and Oubli's number speak with
Gemini Live 1; Gemini Live 1 Duplex is Ask Oubli's voice and Play Oubli (owner 2026-12-18), and Teach Oubli's. The tool set is ``core.live_tools``: the
text agent's tools minus those ``BidiAgent`` cannot run or Gemini Live cannot declare. The browser is
the Electron MCP server (``electron-playwright-mcp``) for the selected target, a native ``MCPClient``
passed in ``tools``.

The phone talks to the same agent: ``device=phone`` gives it the phone's tools from the start (``ren_mcp.phone_clients``)
and ``work`` its work-mode folder, as ``POST /chat`` does. A call to Oubli's number is that agent too: Telnyx streams the
call to ``/call/stream`` (``/call/answer`` is the TeXML that connects it), and ``PUT /call/answering`` chooses whether
this agent or ElevenLabs' voice agent answers.
"""

from __future__ import annotations

import asyncio
import audioop  # the standard library's through Python 3.12, audioop-lts after
import base64
import contextlib
import json
import logging
import os
import time
from typing import Any, Literal
from urllib.parse import parse_qsl, urlencode
from xml.sax.saxutils import quoteattr

from fastapi import APIRouter, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from strands import tool
from strands.bidi import BidiAgent
from strands.bidi.types.agent import BidiAgentInput
from strands.bidi.types.events import BidiAudioDeltaEvent, BidiAudioStopEvent, BidiBargeInEvent, BidiOutputEvent
from strands.bidi.types.media import AudioDelta
from strands.types.tools import ToolContext

from agent.api.core import config
from agent.api.core.dreaming import index_block
from agent.api.core.failure_note import describe
from agent.api.core.live_interactions import DUPLEX, GeminiLiveInteractionsModel
from agent.api.core.live_io import LiveSocketInput, WebSocketOutput, context_text, local_origin
from agent.api.core.live_takeover import pending_work, start_takeover
from agent.api.core.live_tools import close_live_music, create_live_agent, live_id_of
from agent.api.core.panel_browser import default_browser
from agent.api.core.ren_mcp import phone_clients, phone_prompt_section, work_prompt, workspace_prompt_section, workspace_servers
from agent.api.core.retry_policy import backoff_delay, is_deterministic_fatal_error, is_transient_model_error
from agent.api.core.server_pass import has_valid_pass, is_direct_loopback
from agent.api.core.telnyx_auth import consume_stream_token, mint_stream_token, verify_telnyx_webhook
from agent.api.core.telnyx_texts import number_texts

logger = logging.getLogger(__name__)

router = APIRouter()

MODELS = ("gemini-live-1", DUPLEX)
DEFAULT_MODEL = MODELS[0]
#: The desktop picker's voices. Gemini Live 1 speaks any of Google's preset voices
#: (https://aistudio.google.com/docs/live-api/capabilities), so a socket may ask for another, as the phone's Vibe does.
VOICES = ("Puck", "Charon", "Kore", "Fenrir", "Aoede", "Leda", "Orus", "Zephyr")


@router.get("/bidi/settings")
async def live_settings() -> dict:
    # The panel's picker: the panel speaks with Gemini Live 1; Duplex is opened by Ask Oubli's voice and Play Oubli.
    return {"models": [DEFAULT_MODEL], "voices": list(VOICES), "efforts": []}


#: What Oubli does when Duplex opens. Duplex takes no typed turn to start on, so Google's way is to tell it in the system
#: instruction to speak first (https://aistudio.google.com/docs/live-api/duplex, "Greet-first pattern without text turns").
DUPLEX_OPENINGS = {
    "ask": "The user asked you about this page by voice (Ask Oubli). Speak first: greet them in a few words and ask what "
           "they want to know about it. You see the page as they browse.",
    "play": "The user opened Play Oubli to play a game against you. Speak first: greet them and ask which game. For a "
            "board or puzzle game in a browser tab, watch the board on their screen and make your own moves with your "
            "browser tools; for a voice game such as trivia, 20 questions or riddles, play it out loud. Play to win, "
            "keep score and keep it fun.",
}

# Both models think at their highest level, "high" (https://aistudio.google.com/docs/live-api/live-interactions).
THINKING = {"generation_config": {"thinking_level": "high"}}


def live_model(model: str, voice: str) -> GeminiLiveInteractionsModel:
    return GeminiLiveInteractionsModel(
        model_id=model, voice=voice, client_args={"api_key": config.GEMINI_API_KEY}, params=THINKING
    )


@tool(context=True)
def end_conversation(tool_context: ToolContext[BidiAgent]) -> str:
    """End the conversation when the user asks to stop or says goodbye."""
    setattr(tool_context.agent, "_user_stopped", True)
    tool_context.agent.cancel()
    return "Ending conversation."


def _max_recoveries() -> int:
    configured = getattr(config, "RON_LIVE_MAX_RECOVERIES", None)
    raw = configured if configured is not None else os.getenv("RON_LIVE_MAX_RECOVERIES", "3")
    try:
        return max(0, int(raw))
    except (TypeError, ValueError):
        return 3


_HEALTHY_RESET_SECONDS = 60.0


def phone_tools(work: str | None) -> tuple[list[Any], dict[str, Any], str]:
    """The phone's direct tools, extra MCP-routed servers, and instructions.

    Returns ``(clients_and_tools, routed_servers, prompt_text)`` without registering a second
    ``mcp_router`` tool; callers pass ``routed_servers`` as ``extra_routed_servers`` to
    ``create_live_agent``.
    """
    return (
        [*phone_clients(), end_conversation, number_texts],
        workspace_servers(),
        phone_prompt_section(staged=False) + workspace_prompt_section() + work_prompt(work),
    )


async def _read_frame(websocket: WebSocket) -> Any:
    return json.loads(await websocket.receive_text())


async def _handshake(websocket: WebSocket) -> tuple[str, list[dict[str, Any]], dict[str, Any]]:
    """Consume the renderer's opening auth/context frames. Anything else is model input."""
    frame = await _read_frame(websocket)
    pending: list[dict[str, Any]] = []
    auth: dict[str, Any] = {}
    if isinstance(frame, dict) and frame.get("type") == "auth":
        auth = dict(frame)
        frame = await _read_frame(websocket)
    if isinstance(frame, dict) and frame.get("type") == "context":
        if isinstance(frame.get("chat_provider"), str):
            auth.setdefault("chat_provider", frame["chat_provider"])
        if isinstance(frame.get("chat_model"), str):
            auth.setdefault("chat_model", frame["chat_model"])
        context = frame.get("context") if isinstance(frame.get("context"), dict) else {}
        return context_text(context), pending, auth
    if isinstance(frame, dict):
        pending.append(frame)
    return "", pending, auth


async def _issue_scope(agent_scope: str, user_id: str, auth: dict[str, Any]) -> tuple[list[Any], str]:
    """An issue's Live agent: the issue's own tools and instructions (``issue_agents.issue_tools`` and
    ``issue_agent_prompt``, as its Oubli tab has them), acting with the caller's verified project access from the
    renderer's auth frame, checked as ``chat._authorize_issue`` checks it."""
    if not agent_scope.startswith("issue:"):
        return [], ""
    from agent.api.core.issue_agents import issue_agent_prompt, issue_tools
    from agent.api.core.projects import ProjectService, credential_identity

    token, workspace = auth.get("token"), auth.get("workspace")
    identity = await credential_identity(f"Bearer {token}" if isinstance(token, str) and token else "",
                                         workspace if isinstance(workspace, str) else "")
    if not identity.guest and identity.user_id != user_id:
        raise HTTPException(403, "The project credential belongs to another user")
    service = ProjectService(identity)
    issue = await service.issue(agent_scope.removeprefix("issue:"))
    return issue_tools(service, issue), issue_agent_prompt(issue)


async def _send(websocket: WebSocket, payload: dict[str, Any]) -> None:
    await websocket.send_text(json.dumps(payload))


def _music_emitter(websocket: WebSocket) -> Any:
    """Live Music frames (``music_audio_delta`` etc.) ride the same socket as the native ``bidi_*`` events.

    A frame that cannot be sent (socket already closed) is dropped: the music session is closed by the
    socket's ``finally`` and must not fail a tool call over a renderer that went away.
    """
    async def emit(frame: dict[str, Any]) -> None:
        try:
            await websocket.send_text(json.dumps(frame))
        except Exception:
            logger.debug("music frame dropped: socket closed")
    return emit


@router.websocket("/bidi")
async def bidi(
    websocket: WebSocket,
    model: str = DEFAULT_MODEL,
    voice: str = "Kore",
    browser: Literal["user", "cloud"] | None = None,
    user_id: str = "default",
    agent_scope: str = "panel",
    session_id: str = "",
    conversation_id: str = "",
    device: Literal["desktop", "phone"] = "desktop",
    work: str | None = None,
    purpose: Literal["panel", "ask", "play"] = "panel",
) -> None:
    if not local_origin(websocket):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    if model not in MODELS:
        await _send(websocket, {"type": "error", "code": "invalid_settings", "message": "Unsupported Live model."})
        await websocket.close(code=1008)
        return
    # The thread this Live session belongs to (`conversation_id` is the renderer's older name for it).
    # With a thread the BidiAgent carries a native SnapshotSessionManager over the same key as Chat.
    thread_id = (session_id or conversation_id or "").strip()
    agent = None
    live_input: LiveSocketInput | None = None
    auth: dict[str, Any] = {}
    user_stopped = False
    end_reason = "the Live socket closed"
    try:
        context, pending, auth = await _handshake(websocket)
        issue_tools, issue_prompt = await _issue_scope(agent_scope, user_id, auth)
        routed_servers: dict[str, Any] = {}
        # The desktop drives its own window; the phone uses the server's browser.
        target = browser or ("user" if device == "desktop" else default_browser())
        if device == "phone":
            p_tools, routed_servers, prompt = phone_tools(work)
            issue_tools, issue_prompt = [*issue_tools, *p_tools], issue_prompt + prompt
        if model == DUPLEX:
            issue_prompt = "\n\n".join(part for part in (issue_prompt, DUPLEX_OPENINGS.get(purpose, "")) if part)
        full_context = "\n\n".join(part for part in (issue_prompt, context, await index_block(user_id or "default")) if part)
        from agent.api.core.tool_repair import ensure_active_markers_restored

        await ensure_active_markers_restored(user_id or "default")
        agent, prefix = await asyncio.to_thread(
            create_live_agent,
            live_model(model, voice), user_id or "default", agent_scope or "panel", target,
            emit=_music_emitter(websocket), session_id=thread_id or None,
            context=full_context, extra_tools=issue_tools, extra_routed_servers=routed_servers,
        )
        restored = len(agent.messages)
        names = list(agent.tool_names)
        await _send(websocket, {
            "type": "ready",
            "model": model,
            "voice": voice,
            "effort": None,
            "conversation_id": thread_id,
            "session_id": thread_id,
            "tools": names,
            # `snapshot`: the native session manager restored this thread's messages on construction.
            "history_source": "snapshot" if restored else ("client" if context else "none"),
            "restored_messages": restored,
            "music": any(name.startswith("music_") for name in names),
            "music_max_seconds": config.LIVE_MUSIC_RECORD_SECONDS,
            "agent_id": live_id_of(agent),
        })
        if not any(name.startswith(f"{prefix}_") for name in names):
            await _send(websocket, {
                "type": "warning",
                "code": "browser_tools_unavailable",
                "message": f"The Electron MCP server ({prefix}) connected but published no tools.",
            })
        recoveries = 0
        max_recoveries = _max_recoveries()
        while True:
            live_input = LiveSocketInput(websocket, pending, duplex=model == DUPLEX)
            started_at = time.monotonic()
            try:
                await agent.run(
                    inputs=[live_input],
                    outputs=[WebSocketOutput(websocket)],
                )
                if live_input.stop_requested or getattr(agent, "_user_stopped", False):
                    user_stopped = True
                break
            except WebSocketDisconnect:
                if live_input.stop_requested or getattr(agent, "_user_stopped", False):
                    user_stopped = True
                raise
            except Exception as error:
                if live_input.stop_requested or getattr(agent, "_user_stopped", False):
                    user_stopped = True
                    break
                if time.monotonic() - started_at > _HEALTHY_RESET_SECONDS:
                    recoveries = 0
                if is_deterministic_fatal_error(error) or not is_transient_model_error(error) or recoveries >= max_recoveries:
                    raise
                recoveries += 1
                delay = backoff_delay(recoveries)
                logger.warning(
                    "session=<%s>, recovery=<%d/%d>, delay=<%.2fs>, error=<%s> | respawning the Live agent",
                    thread_id, recoveries, max_recoveries, delay, error,
                )
                await asyncio.sleep(delay)
                messages = None if thread_id else agent.messages
                await close_live_music(agent)
                await asyncio.to_thread(agent.tool_registry.cleanup)
                # A BidiAgent takes no plugins, so the fresh agent reads why the last one stopped in its system prompt.
                full_context = "\n\n".join(part for part in (issue_prompt, context, await index_block(user_id or "default"),
                                                             describe(error)) if part)
                agent, prefix = await asyncio.to_thread(
                    create_live_agent,
                    live_model(model, voice), user_id or "default", agent_scope or "panel", target,
                    emit=_music_emitter(websocket), session_id=thread_id or None, messages=messages,
                    context=full_context, extra_tools=issue_tools, extra_routed_servers=routed_servers,
                )
                pending = []
    except WebSocketDisconnect:
        end_reason = "the app disconnected"
    except Exception as error:
        logger.exception("Live session failed")
        end_reason = f"the Live session failed: {type(error).__name__}"
        try:
            await _send(websocket, {"type": "error", "code": "live_failed", "message": str(error)})
            # The phone reads only the close frame: Starlette close(code, reason) (ASGI 2.3 close reason); its reason
            # holds at most 123 bytes (RFC 6455, section 5.5: control frames carry 125 bytes, the code takes 2).
            await websocket.close(code=1011, reason=str(error).encode()[:123].decode(errors="ignore"))
        except Exception:
            pass
    finally:
        if agent is not None:
            user_stopped = user_stopped or bool(
                getattr(agent, "_user_stopped", False) or (live_input is not None and live_input.stop_requested)
            )
            try:
                await close_live_music(agent)
            except Exception:
                logger.exception("Live music cleanup failed")
            try:
                await asyncio.to_thread(agent.tool_registry.cleanup)
            except Exception:
                logger.exception("Live tool cleanup failed")
            if not user_stopped:
                await _maybe_take_over(
                    websocket, agent, thread_id, user_id or "default", agent_scope or "panel", end_reason, auth=auth
                )


async def _resolve_takeover_selection(
    manager: Any,
    user_id: str,
    thread_id: str,
    auth: dict[str, Any] | None,
) -> tuple[str, str] | None:
    """Resolve the takeover model: thread's existing selection -> handshake choice -> default_selection()."""
    from agent.api.core.panel_agent import configured_providers, default_selection

    configured = set(configured_providers())
    if not configured:
        return None
    if hasattr(manager, "get"):
        try:
            existing = await manager.get(user_id, thread_id)
        except Exception:
            existing = None
        selection = getattr(existing, "selection", None) if existing is not None else None
        if isinstance(selection, dict):
            sel_provider = selection.get("provider")
            sel_model = selection.get("model_id")
            if isinstance(sel_provider, str) and sel_provider in configured and isinstance(sel_model, str) and sel_model.strip():
                return sel_provider, sel_model.strip()
    if isinstance(auth, dict):
        hs_provider = auth.get("chat_provider")
        hs_model = auth.get("chat_model")
        if isinstance(hs_provider, str) and hs_provider in configured and isinstance(hs_model, str) and hs_model.strip():
            return hs_provider, hs_model.strip()
    return default_selection()


async def _maybe_take_over(
    websocket: WebSocket,
    agent: Any,
    thread_id: str,
    user_id: str,
    agent_scope: str,
    reason: str,
    *,
    auth: dict[str, Any] | None = None,
) -> None:
    """Live ended with work pending -> the Chat agent finishes the thread on the cloud browser.

    Only for threads (a ``session_id`` was given, so the BidiAgent persisted natively) and only when
    the recorded thread ends on unfinished tool work. The runtime is the one ``main.py`` started; a
    thread that already has a reserved run is left alone (409 inside ``start``).
    """
    if not thread_id or not config.LIVE_TAKEOVER_ENABLED or not pending_work(list(agent.messages)):
        return
    manager = getattr(websocket.app.state, "panel_runtime", None)
    if manager is None:
        return
    selected = await _resolve_takeover_selection(manager, user_id, thread_id, auth)
    if selected is None:
        logger.warning("session=<%s> | live takeover skipped: no Chat provider configured", thread_id)
        return
    provider, model_id = selected
    try:
        await start_takeover(
            manager,
            user_id=user_id,
            session_id=thread_id,
            destination=agent_scope if agent_scope in ("panel", "search", "build") else "panel",
            provider=provider,
            model_id=model_id,
            reason=reason,
        )
    except Exception:
        logger.exception("session=<%s> | live takeover could not start", thread_id)


# A call to Oubli's number reaches Oubli as Telnyx's media stream: G.711 at 8 kHz both ways, each frame base64 in JSON
# (https://developers.telnyx.com/docs/voice/programmable-voice/media-streaming.md). Gemini Live takes the caller's audio
# at 16 kHz PCM (https://aistudio.google.com/docs/live-api/live-interactions, `input_stream` "audio/pcm;rate=16000") and
# talks PCM at 24 kHz, so the caller's voice is brought up to 16 kHz and Oubli's down to the call's rate.
CALL_RATE = 8000
LIVE_INPUT_RATE = 16000
CALL_CHUNK_BYTES = 160  # 20 ms of 8 kHz G.711 (PCMU/PCMA)
CALL_CHUNK_INTERVAL_S = 0.02
CALL_CODECS = {"PCMU": (audioop.ulaw2lin, audioop.lin2ulaw), "PCMA": (audioop.alaw2lin, audioop.lin2alaw)}
CALL_SILENCE_BYTE = {"PCMU": b"\xff", "PCMA": b"\xd5"}
ANSWERING = config.SESSION_STORAGE_DIR / "answering.json"


def _phone_number() -> str:
    return str(getattr(config, "TELNYX_PHONE_NUMBER", None) or getattr(config, "TELNYX_FROM_NUMBER", "")).strip()


class _CallEnded(Exception):
    """Raised when Telnyx sends a ``stop`` event indicating the call ended."""


class TelnyxMediaFormat(BaseModel):
    encoding: Literal["PCMU", "PCMA"]


class TelnyxStart(BaseModel):
    stream_id: str | None = None
    caller: str = Field(alias="from")
    called: str = Field(alias="to")
    media_format: TelnyxMediaFormat
    custom_parameters: dict[str, Any] = Field(default_factory=dict)


class TelnyxMedia(BaseModel):
    payload: str


class TelnyxFrame(BaseModel):
    """A frame from Telnyx's stream; `connected`, `mark` and `dtmf` frames carry neither `start` nor `media`."""

    event: str
    stream_id: str | None = None
    start: TelnyxStart | None = None
    media: TelnyxMedia | None = None


class CallAudio:
    """The caller's voice, one Telnyx media frame at a time, as 16-bit PCM at 16 kHz."""

    def __init__(self, websocket: WebSocket, encoding: Literal["PCMU", "PCMA"]) -> None:
        self.websocket = websocket
        self.decode = CALL_CODECS[encoding][0]
        self.state: Any = None

    async def start(self, agent: Any) -> None:
        return

    async def stop(self) -> None:
        return

    async def __call__(self) -> BidiAgentInput:
        while True:
            frame = TelnyxFrame.model_validate_json(await self.websocket.receive_text())
            if frame.event == "stop":
                raise _CallEnded()
            if frame.media is not None:
                pcm, self.state = audioop.ratecv(self.decode(base64.b64decode(frame.media.payload), 2), 2, 1,
                                                 CALL_RATE, LIVE_INPUT_RATE, self.state)
                return AudioDelta(format="pcm", source={"bytes": pcm})


class Call:
    """Oubli's voice to the caller as paced 20 ms (160-byte) Telnyx RTP media frames."""

    def __init__(self, websocket: WebSocket, encoding: Literal["PCMU", "PCMA"], *, stream_id: str | None = None) -> None:
        self.websocket = websocket
        self.encoding = encoding
        self.encode = CALL_CODECS[encoding][1]
        self.silence_byte = CALL_SILENCE_BYTE[encoding]
        self.stream_id = stream_id
        self.state: Any = None
        self._buf = bytearray()
        self._queue: asyncio.Queue[bytes] = asyncio.Queue()
        self._pacer: asyncio.Task[None] | None = None

    async def start(self, agent: Any) -> None:
        if self._pacer is None or self._pacer.done():
            self._pacer = asyncio.create_task(self._pace())

    async def stop(self) -> None:
        if self._pacer is not None:
            task, self._pacer = self._pacer, None
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    def _enqueue_complete_chunks(self) -> None:
        while len(self._buf) >= CALL_CHUNK_BYTES:
            chunk = bytes(self._buf[:CALL_CHUNK_BYTES])
            del self._buf[:CALL_CHUNK_BYTES]
            self._queue.put_nowait(chunk)

    def _clear_pending(self) -> None:
        self._buf.clear()
        while True:
            try:
                self._queue.get_nowait()
            except asyncio.QueueEmpty:
                break

    async def _pace(self) -> None:
        loop = asyncio.get_running_loop()
        next_at = loop.time()
        while True:
            chunk = await self._queue.get()
            now = loop.time()
            if now - next_at > CALL_CHUNK_INTERVAL_S * 2:
                next_at = now
            wait = next_at - now
            if wait > 0:
                await asyncio.sleep(wait)
            payload: dict[str, Any] = {
                "event": "media",
                "media": {"payload": base64.b64encode(chunk).decode("ascii")},
            }
            if self.stream_id:
                payload["stream_id"] = self.stream_id
            try:
                await self.websocket.send_json(payload)
            except (WebSocketDisconnect, RuntimeError):
                return
            next_at = max(next_at + CALL_CHUNK_INTERVAL_S, loop.time())

    async def __call__(self, event: BidiOutputEvent) -> None:
        if isinstance(event, BidiAudioDeltaEvent):
            pcm, self.state = audioop.ratecv(base64.b64decode(event.audio), 2, 1, event.sample_rate, CALL_RATE, self.state)
            self._buf.extend(self.encode(pcm, 2))
            self._enqueue_complete_chunks()
        elif isinstance(event, BidiAudioStopEvent):
            if self._buf:
                remainder = len(self._buf) % CALL_CHUNK_BYTES
                if remainder:
                    self._buf.extend(self.silence_byte * (CALL_CHUNK_BYTES - remainder))
                self._enqueue_complete_chunks()
        elif isinstance(event, BidiBargeInEvent):
            self._clear_pending()
            clear_payload: dict[str, Any] = {"event": "clear"}
            if self.stream_id:
                clear_payload["stream_id"] = self.stream_id
            await self.websocket.send_json(clear_payload)


class Answering(BaseModel):
    """Who answers Oubli's number (Gemini Live via TeXML)."""

    provider: str = "gemini"
    user_id: str
    voice: str = "Algieba"


def _answering(default_user_id: str) -> Answering:
    if ANSWERING.is_file():
        return Answering.model_validate_json(ANSWERING.read_text(encoding="utf-8"))
    return Answering(provider="gemini", user_id=default_user_id)


@router.put("/call/answering")
async def answer_with(choice: Answering) -> None:
    if choice.provider != "gemini":
        raise HTTPException(status_code=400, detail="Only Gemini Live answering is supported on Ren's number")
    from telnyx import AsyncTelnyx

    number_value = _phone_number()
    async with AsyncTelnyx(api_key=os.environ["TELNYX_API_KEY"]) as telnyx:
        async for number in telnyx.phone_numbers.list(filter={"phone_number": number_value}):
            await telnyx.phone_numbers.update(number.id, connection_id=os.environ["TELNYX_TEXML_APPLICATION"])
    ANSWERING.write_text(choice.model_dump_json(), encoding="utf-8")


@router.api_route("/call/answer", methods=["GET", "POST"])
async def answer(request: Request) -> Response:
    """The TeXML that connects an inbound or outbound call to `/call/stream` as a bidirectional stream.

    Authenticated by Telnyx Ed25519 signature verification (or Ren pass / direct loopback when
    ``TELNYX_PUBLIC_KEY`` is unset). Mints a single-use 60 s ``stream_token`` passed via TeXML
    ``<Parameter>`` instead of a static query-string credential.
    """
    raw_body = await request.body()
    verify_telnyx_webhook(request, raw_body)
    stream_token = mint_stream_token()
    kept_query = [(k, v) for k, v in parse_qsl(request.url.query, keep_blank_values=True) if k != "token"]
    query = urlencode(kept_query)
    stream = quoteattr(f"wss://{request.url.netloc}/call/stream" + (f"?{query}" if query else ""))
    token_attr = quoteattr(stream_token)
    return Response(
        f'<?xml version="1.0" encoding="UTF-8"?><Response><Connect><Stream url={stream} '
        'bidirectionalMode="rtp" bidirectionalCodec="PCMU" bidirectionalSamplingRate="8000" codec="PCMU">'
        f'<Parameter name="stream_token" value={token_attr}/></Stream></Connect></Response>',
        media_type="application/xml",
    )


@router.websocket("/call/stream")
async def call(websocket: WebSocket) -> None:
    """An inbound or outbound call on Oubli's number: the Live agent, with the phone's tools, for the number's owner."""
    await websocket.accept()
    params = websocket.query_params
    direction = (params.get("direction") or "inbound").strip().lower()
    choice = _answering(params.get("user_id") or "default")
    start: TelnyxStart | None = None
    stream_id: str | None = None
    try:
        while start is None:
            frame = TelnyxFrame.model_validate_json(await asyncio.wait_for(websocket.receive_text(), timeout=10.0))
            if frame.event == "stop":
                await websocket.close(code=1000)
                return
            if frame.start is not None:
                start = frame.start
                stream_id = frame.stream_id or frame.start.stream_id
    except (WebSocketDisconnect, TimeoutError):
        with contextlib.suppress(Exception):
            await websocket.close(code=1008, reason="Call stream start timed out")
        return
    stream_token = (start.custom_parameters or {}).get("stream_token")
    if not (
        consume_stream_token(stream_token if isinstance(stream_token, str) else None)
        or has_valid_pass(websocket, allow_call_token=True)
        or is_direct_loopback(websocket)
    ):
        await websocket.close(code=1008, reason="Unauthorized call stream")
        return
    number_value = _phone_number()
    if direction == "outbound":
        lines = [f"## Outbound phone call\nYou placed this call from {start.caller or number_value} to {start.called}."]
        lines += [f"{label}: {value}" for label, name in (("Goal", "purpose"), ("Context", "context"), ("Opening line", "opening"))
                  if (value := (params.get(name) or "").strip())]
        lines.append("Greet the person as soon as the call connects and carry out the goal clearly and naturally.")
    else:
        lines = [f"## Phone call\n{start.caller} is calling Oubli's number ({start.called}). You are answering it by voice."]
    p_tools, routed_servers, prompt = phone_tools(None)
    context = "\n".join(lines) + prompt + "\n\n" + await index_block(choice.user_id)
    encoding = start.media_format.encoding

    def build(messages: Any = None, failure: str = "") -> tuple[BidiAgent, str]:
        return create_live_agent(
            live_model(DEFAULT_MODEL, choice.voice),
            choice.user_id,
            "panel",
            default_browser(),
            context=context + (f"\n\n{failure}" if failure else ""),
            messages=messages,
            extra_tools=p_tools,
            extra_routed_servers=routed_servers,
        )

    agent, _ = await asyncio.to_thread(build)
    recoveries = 0
    max_recoveries = _max_recoveries()
    try:
        while True:
            started_at = time.monotonic()
            try:
                await agent.run(
                    inputs=[CallAudio(websocket, encoding)],
                    outputs=[Call(websocket, encoding, stream_id=stream_id)],
                )
                break
            except (_CallEnded, WebSocketDisconnect):
                break
            except Exception as error:
                if time.monotonic() - started_at > _HEALTHY_RESET_SECONDS:
                    recoveries = 0
                if is_deterministic_fatal_error(error) or not is_transient_model_error(error) or recoveries >= max_recoveries:
                    logger.exception("Call stream failed")
                    with contextlib.suppress(Exception):
                        await _send(websocket, {"type": "error", "code": "live_failed", "message": str(error)})
                        await websocket.close(code=1011)
                    break
                recoveries += 1
                delay = backoff_delay(recoveries)
                logger.warning(
                    "call stream recovery=<%d/%d>, delay=<%.2fs>, error=<%s> | respawning the Live agent",
                    recoveries, max_recoveries, delay, error,
                )
                await asyncio.sleep(delay)
                await asyncio.to_thread(agent.tool_registry.cleanup)
                agent, _ = await asyncio.to_thread(build, agent.messages, describe(error))
    finally:
        await asyncio.to_thread(agent.tool_registry.cleanup)
