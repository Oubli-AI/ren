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
import json
import logging
import os
from typing import Any, Literal
from urllib.parse import urlencode
from xml.sax.saxutils import quoteattr

from fastapi import APIRouter, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from strands import tool
from strands.bidi import BidiAgent
from strands.bidi.types.agent import BidiAgentInput
from strands.bidi.types.events import BidiAudioDeltaEvent, BidiBargeInEvent, BidiOutputEvent
from strands.bidi.types.media import AudioDelta
from strands.types.tools import ToolContext
from strands.vended_tools import make_mcp_router

from agent.api.core import config
from agent.api.core.dreaming import index_block
from agent.api.core.failure_note import describe
from agent.api.core.live_interactions import DUPLEX, GeminiLiveInteractionsModel
from agent.api.core.live_io import LiveSocketInput, WebSocketOutput, context_text, local_origin
from agent.api.core.live_takeover import pending_work, start_takeover
from agent.api.core.live_tools import build_live_tools, close_live_music, create_live_agent, live_id_of
from agent.api.core.panel_browser import default_browser
from agent.api.core.ren_mcp import phone_clients, phone_prompt_section, work_prompt, workspace_prompt_section, workspace_servers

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
    tool_context.agent.cancel()
    return "Ending conversation."


@tool
def matrix_show(
    preset: Literal["voice", "loader", "pulse", "wave", "snake", "chevron_left", "chevron_right", "digit", "pattern"],
    digit: int | None = None,
    pattern: list[list[float]] | None = None,
    brightness: float | None = None,
    fps: float | None = None,
    loop: bool | None = None,
) -> str:
    """You appear on the user's screen as a 7 by 7 LED Matrix (ElevenLabs UI's Matrix) while you talk. By itself it
    follows you: a loader while connecting, a pulse while you listen, a snake while a tool runs, and a VU meter of your
    own voice while you speak. Call this to choose what it shows instead, with the Matrix's own controls: an animation
    preset (loader, pulse, wave, snake), a chevron (chevron_left, chevron_right) to point, a digit 0 to 9, or your own
    still pattern. Your choice stays on screen until you call this again; call it with preset "voice" to give the
    Matrix back to your voice.

    Args:
        preset: What the Matrix shows: voice (it follows your voice again), loader, pulse, wave or snake (its
            animations), chevron_left or chevron_right, digit (needs digit), or pattern (needs pattern).
        digit: With preset digit: the digit to show, 0 to 9.
        pattern: With preset pattern: your own still frame, up to 7 rows from the top, each up to 7 cells from the
            left, every cell from 0 (off) to 1 (fully lit).
        brightness: Optional: how bright the lit cells are, from 0 to 1 (1 unless you say).
        fps: Optional, for an animation: frames per second (12 unless you say).
        loop: Optional, for an animation: whether it repeats (it does unless you say false).
    """
    if preset == "digit" and (digit is None or not 0 <= digit <= 9):
        raise ValueError("A digit preset needs digit, 0 to 9.")
    if preset == "pattern" and not pattern:
        raise ValueError("A pattern preset needs pattern: rows of 0 to 1, at most 7 by 7.")
    return "Shown."


def phone_tools(work: str | None) -> tuple[list[Any], str]:
    """The phone's tools and instructions for a conversation started on the phone or a call to Oubli's number."""
    # Desktop Commander's input schemas reach Gemini Live only through Strands' MCP router (live_tools). Named apart from
    # live_tools' mcp_router: of two tools with one name, Strands keeps the last.
    servers = workspace_servers()
    return ([*phone_clients(wait=False), *([make_mcp_router(name="computer_router", servers=servers)] if servers else []), end_conversation],
            phone_prompt_section(staged=False) + workspace_prompt_section() + work_prompt(work))


async def warm_live() -> None:
    """Build a voice conversation's tools and memory index once, as a call to Oubli's number builds them. Their modules
    load on first use: about 18 s measured on a fresh server, which the first call or voice chat after a start would
    otherwise spend in silence. The server runs this at start, before it takes a request (``main.lifespan``)."""
    user_id = _answering("default").user_id
    phone_tools(None)
    await index_block(user_id)
    await asyncio.to_thread(build_live_tools, user_id, "panel")


async def _read_frame(websocket: WebSocket) -> Any:
    return json.loads(await websocket.receive_text())


async def _handshake(websocket: WebSocket) -> tuple[str, list[dict[str, Any]], dict[str, Any]]:
    """Consume the renderer's opening auth/context frames. Anything else is model input."""
    frame = await _read_frame(websocket)
    pending: list[dict[str, Any]] = []
    auth: dict[str, Any] = {}
    if isinstance(frame, dict) and frame.get("type") == "auth":
        auth = frame
        frame = await _read_frame(websocket)
    if isinstance(frame, dict) and frame.get("type") == "context":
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
    end_reason = "the Live socket closed"
    try:
        context, pending, auth = await _handshake(websocket)
        issue_tools, issue_prompt = await _issue_scope(agent_scope, user_id, auth)
        # The desktop drives its own window; the phone uses the server's browser.
        target = browser or ("user" if device == "desktop" else default_browser())
        if device == "phone":
            tools, prompt = phone_tools(work)
            issue_tools, issue_prompt = [*issue_tools, *tools], issue_prompt + prompt
        # The app shows the voice as ElevenLabs UI's Matrix; the agent chooses what it shows, as the ElevenLabs voice does.
        issue_tools = [*issue_tools, matrix_show]
        if model == DUPLEX:
            issue_prompt = "\n\n".join(part for part in (issue_prompt, DUPLEX_OPENINGS.get(purpose, "")) if part)
        full_context = "\n\n".join(part for part in (issue_prompt, context, await index_block(user_id or "default")) if part)
        from agent.api.core.tool_repair import ensure_active_markers_restored

        await ensure_active_markers_restored(user_id or "default")
        agent, prefix = await asyncio.to_thread(
            create_live_agent,
            live_model(model, voice), user_id or "default", agent_scope or "panel", target,
            emit=_music_emitter(websocket), session_id=thread_id or None,
            context=full_context, extra_tools=issue_tools,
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
        while True:
            try:
                await agent.run(
                    inputs=[LiveSocketInput(websocket, pending, duplex=model == DUPLEX)],
                    outputs=[WebSocketOutput(websocket)],
                )
                break
            except WebSocketDisconnect:
                raise
            except Exception as error:
                # BidiAgent already replaces its connection on a timeout or the provider's limit, keeping the
                # history (bidi docs, Connection restarts); any other failure gets a fresh agent: a thread's
                # restores from its session manager, an unsaved conversation is handed over as messages. Every
                # time, until the app disconnects.
                recoveries += 1
                logger.warning("session=<%s>, recovery=<%d>, error=<%s> | respawning the Live agent",
                               thread_id, recoveries, error)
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
                    context=full_context, extra_tools=issue_tools,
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
            try:
                await close_live_music(agent)
            except Exception:
                logger.exception("Live music cleanup failed")
            try:
                agent.tool_registry.cleanup()
            except Exception:
                logger.exception("Live tool cleanup failed")
            await _maybe_take_over(websocket, agent, thread_id, user_id or "default", agent_scope or "panel", end_reason)


async def _maybe_take_over(websocket: WebSocket, agent: Any, thread_id: str, user_id: str, agent_scope: str, reason: str) -> None:
    """Live ended with work pending -> the Chat agent finishes the thread on the cloud browser.

    Only for threads (a ``session_id`` was given, so the BidiAgent persisted natively) and only when
    the recorded thread ends on unfinished work. The runtime is the one ``main.py`` started; a thread
    that already has a reserved run is left alone (409 inside ``start``).
    """
    if not thread_id or not config.LIVE_TAKEOVER_ENABLED or not pending_work(list(agent.messages)):
        return
    manager = getattr(websocket.app.state, "panel_runtime", None)
    if manager is None:
        return
    from agent.api.core.panel_agent import configured_providers, provider_default_model

    providers = configured_providers()
    if not providers:
        logger.warning("session=<%s> | live takeover skipped: no Chat provider configured", thread_id)
        return
    provider = providers[0]
    try:
        await start_takeover(manager, user_id=user_id, session_id=thread_id, destination=agent_scope if agent_scope in ("panel", "search", "build") else "panel",
                             provider=provider, model_id=provider_default_model(provider), reason=reason)
    except Exception:
        logger.exception("session=<%s> | live takeover could not start", thread_id)


# A call to Oubli's number reaches Oubli as Telnyx's media stream: G.711 at 8 kHz both ways, each frame base64 in JSON
# (https://developers.telnyx.com/docs/voice/programmable-voice/media-streaming.md). Gemini Live takes the caller's audio
# at 16 kHz PCM (https://aistudio.google.com/docs/live-api/live-interactions, `input_stream` "audio/pcm;rate=16000") and
# talks PCM at 24 kHz, so the caller's voice is brought up to 16 kHz and Oubli's down to the call's rate.
CALL_RATE = 8000
LIVE_INPUT_RATE = 16000
CALL_CODECS = {"PCMU": (audioop.ulaw2lin, audioop.lin2ulaw), "PCMA": (audioop.alaw2lin, audioop.lin2alaw)}
#: Oubli's number. ElevenLabs' voice agent answers it on its SIP connection (`TELNYX_ELEVENLABS_CONNECTION`), Oubli through
#: the TeXML application whose voice URL is `/call/answer` (`TELNYX_TEXML_APPLICATION`); Telnyx routes a number to one
#: connection or application (https://developers.telnyx.com/api-reference/phone-numbers/update-a-phone-number).
NUMBER = "+17608769757"
ANSWERING = config.SESSION_STORAGE_DIR / "answering.json"


class TelnyxMediaFormat(BaseModel):
    encoding: Literal["PCMU", "PCMA"]


class TelnyxStart(BaseModel):
    caller: str = Field(alias="from")
    called: str = Field(alias="to")
    media_format: TelnyxMediaFormat


class TelnyxMedia(BaseModel):
    payload: str


class TelnyxFrame(BaseModel):
    """A frame from Telnyx's stream; `connected`, `mark` and `dtmf` frames carry neither `start` nor `media`."""

    event: str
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
            if frame.media is not None:
                pcm, self.state = audioop.ratecv(self.decode(base64.b64decode(frame.media.payload), 2), 2, 1,
                                                 CALL_RATE, LIVE_INPUT_RATE, self.state)
                return AudioDelta(format="pcm", source={"bytes": pcm})


class Call:
    """Oubli's voice to the caller as Telnyx media frames; a barge-in clears what Telnyx hasn't played yet."""

    def __init__(self, websocket: WebSocket, encoding: Literal["PCMU", "PCMA"]) -> None:
        self.websocket = websocket
        self.encode = CALL_CODECS[encoding][1]
        self.state: Any = None

    async def start(self, agent: Any) -> None:
        return

    async def stop(self) -> None:
        return

    async def __call__(self, event: BidiOutputEvent) -> None:
        if isinstance(event, BidiAudioDeltaEvent):
            pcm, self.state = audioop.ratecv(base64.b64decode(event.audio), 2, 1, event.sample_rate, CALL_RATE, self.state)
            await self.websocket.send_json({"event": "media", "media": {"payload": base64.b64encode(self.encode(pcm, 2)).decode()}})
        elif isinstance(event, BidiBargeInEvent):
            await self.websocket.send_json({"event": "clear"})


class Answering(BaseModel):
    """Who answers Oubli's number, chosen in the phone's Settings › Agents: ElevenLabs' voice agent, or Oubli."""

    provider: str
    user_id: str
    voice: str = "Algieba"


def _answering(default_user_id: str) -> Answering:
    if ANSWERING.is_file():
        return Answering.model_validate_json(ANSWERING.read_text(encoding="utf-8"))
    return Answering(provider="gemini", user_id=default_user_id)


@router.put("/call/answering")
async def answer_with(choice: Answering) -> None:
    from telnyx import AsyncTelnyx

    async with AsyncTelnyx(api_key=os.environ["TELNYX_API_KEY"]) as telnyx:
        async for number in telnyx.phone_numbers.list(filter={"phone_number": NUMBER}):
            await telnyx.phone_numbers.update(number.id, connection_id=os.environ[
                "TELNYX_ELEVENLABS_CONNECTION" if choice.provider == "elevenlabs" else "TELNYX_TEXML_APPLICATION"])
    ANSWERING.write_text(choice.model_dump_json(), encoding="utf-8")


@router.api_route("/call/answer", methods=["GET", "POST"])
async def answer(request: Request) -> Response:
    """The TeXML that connects an inbound or outbound call to `/call/stream` as a bidirectional stream (TeXML `<Connect>`
    and `<Stream>`, https://developers.telnyx.com/docs/voice/programmable-voice/texml-verbs/stream.md). The server's proxy
    takes the stream's token out of the URL, so no log keeps it, and passes it in `X-Call-Token`."""
    query = "&".join(part for part in (urlencode({"token": request.headers.get("x-call-token", "")}), request.url.query) if part)
    stream = quoteattr(f"wss://{request.url.netloc}/call/stream?{query}")
    return Response(
        f'<?xml version="1.0" encoding="UTF-8"?><Response><Connect><Stream url={stream} '
        'bidirectionalMode="rtp" bidirectionalCodec="PCMU" codec="PCMU"/></Connect></Response>',
        media_type="application/xml",
    )


@router.websocket("/call/stream")
async def call(websocket: WebSocket) -> None:
    """An inbound or outbound call on Oubli's number: the Live agent, with the phone's tools, for the number's owner."""
    await websocket.accept()
    params = websocket.query_params
    direction = (params.get("direction") or "inbound").strip().lower()
    choice = _answering(params.get("user_id") or "default")
    if choice.provider == "elevenlabs" and direction != "outbound":
        await websocket.close(reason="ElevenLabs answers Oubli's number")
        return
    start = None
    while start is None:
        start = TelnyxFrame.model_validate_json(await websocket.receive_text()).start
    if direction == "outbound":
        lines = [f"## Outbound phone call\nYou placed this call from {start.caller or NUMBER} to {start.called}."]
        lines += [f"{label}: {value}" for label, name in (("Goal", "purpose"), ("Context", "context"), ("Opening line", "opening"))
                  if (value := (params.get(name) or "").strip())]
        lines.append("Greet the person as soon as the call connects and carry out the goal clearly and naturally.")
    else:
        lines = [f"## Phone call\n{start.caller} is calling Oubli's number ({start.called}). You are answering it by voice."]
    tools, prompt = phone_tools(None)
    context = "\n".join(lines) + prompt + "\n\n" + await index_block(choice.user_id)
    encoding = start.media_format.encoding
    def build(messages: Any = None, failure: str = "") -> tuple[BidiAgent, str]:
        return create_live_agent(live_model(DEFAULT_MODEL, choice.voice), choice.user_id, "panel", default_browser(),
                                 context=context + (f"\n\n{failure}" if failure else ""), messages=messages, extra_tools=tools)

    agent, _ = await asyncio.to_thread(build)
    try:
        while True:
            try:
                await agent.run(inputs=[CallAudio(websocket, encoding)], outputs=[Call(websocket, encoding)])
                break
            except WebSocketDisconnect:
                break
            except Exception as error:
                # As /bidi: a fresh agent with the call so far, until the caller hangs up.
                await asyncio.to_thread(agent.tool_registry.cleanup)
                agent, _ = await asyncio.to_thread(build, agent.messages, describe(error))
    finally:
        agent.tool_registry.cleanup()
