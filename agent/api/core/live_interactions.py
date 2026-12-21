"""Gemini Live 1 and Gemini Live 1 Duplex on Google's Live Interactions API, as a Strands ``BidiModel``.

Strands' ``GoogleGeminiLiveModel`` connects only through BidiGenerateContent (``client.aio.live.connect``), and
``gemini-live-duplex-1`` is served only on Live Interactions (https://aistudio.google.com/docs/models/gemini-live-duplex-1).
Strands' docs say to subclass ``BidiModel`` for a realtime model it doesn't support yet
(https://strandsagents.com/docs/user-guide/sdk/bidi/models/ , "Custom providers"). Every call below is Google's SDK as
https://aistudio.google.com/docs/live-api/live-interactions and https://aistudio.google.com/docs/live-api/duplex write
it: ``interactions.create`` with ``store: false``, ``interactions.connect`` on ``v1beta``, the client and server events,
reconnection to the same interaction id, create-time silent history, and on Duplex the zero-PCM keepalive.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import logging
import uuid
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from typing import Any, cast

from google import genai
from google.genai import errors as genai_errors, interactions
from strands.bidi.models.configs import AudioConfig, AudioStreamConfig, ModelConfig
from strands.bidi.models.model import AudioCapable, BidiModel, ConnectionTimeoutError
from strands.bidi.types.content import BidiContentDelta, BidiMessage
from strands.bidi.types.events import (
    BidiAudioDeltaEvent,
    BidiAudioStartEvent,
    BidiAudioStopEvent,
    BidiBargeInEvent,
    BidiConnectionStartEvent,
    BidiOutputEvent,
    BidiResponseStartEvent,
    BidiResponseStopEvent,
    BidiToolUseBlocksEvent,
    BidiTranscriptDeltaEvent,
    BidiTranscriptStartEvent,
    BidiTranscriptStopEvent,
    BidiUsageEvent,
    Role,
)
from strands.bidi.types.media import AudioDelta
from strands.types.content import Messages, TextBlock
from strands.types.exceptions import ModelThrottledException
from strands.types.tools import ToolResultBlock, ToolSpec, ToolUse
from typing_extensions import Unpack, override

logger = logging.getLogger(__name__)

API_VERSION = "v1beta"
DUPLEX = "gemini-live-duplex-1"
# Duplex over WebSocket needs continuous zero-PCM while the user is silent, muted or a tool runs: Google's example
# sends 3200 bytes (100 ms of 16 kHz 16-bit mono) every 100 ms (https://aistudio.google.com/docs/live-api/duplex).
SILENCE = base64.b64encode(bytes(3200)).decode("ascii")
SILENCE_EVERY_S = 0.1

_DOCUMENT_MIME: dict[str, str] = {
    "pdf": "application/pdf",
    "txt": "text/plain",
    "csv": "text/csv",
    "html": "text/html",
    "htm": "text/html",
    "md": "text/markdown",
    "json": "application/json",
    "xml": "application/xml",
}


def _is_rate_limit(error: BaseException) -> bool:
    return (
        (isinstance(error, genai_errors.APIError) and error.code == 429)
        or getattr(error, "status_code", None) == 429
        or getattr(error, "code", None) == 429
    )


def _media_to_subcontent(kind: str, media: Any) -> dict[str, Any] | None:
    if not isinstance(media, dict):
        return None
    fmt = str(media.get("format") or "").strip().lower()
    if kind == "image":
        mime = f"image/{'jpeg' if fmt == 'jpg' else (fmt or 'png')}"
    elif kind == "document":
        mime = fmt if "/" in fmt else _DOCUMENT_MIME.get(fmt, f"application/{fmt or 'octet-stream'}")
    elif kind == "video":
        mime = fmt if "/" in fmt else f"video/{fmt or 'mp4'}"
    elif kind == "audio":
        mime = fmt if "/" in fmt else f"audio/{fmt or 'wav'}"
    else:
        return None
    source = media.get("source")
    if not isinstance(source, dict):
        return None
    raw = source.get("bytes")
    if isinstance(raw, (bytes, bytearray, memoryview)):
        return {"type": kind, "mime_type": mime, "data": base64.b64encode(bytes(raw)).decode("ascii")}
    if isinstance(raw, str) and raw:
        return {"type": kind, "mime_type": mime, "data": raw}
    uri = source.get("uri") or source.get("url")
    if isinstance(uri, str) and uri:
        return {"type": kind, "mime_type": mime, "uri": uri}
    return None


@dataclass
class _Turn:
    """One connection's open response, audio stream and transcripts."""

    response_id: str | None = None
    audio_id: str | None = None
    transcripts: dict[str, Role] = field(default_factory=dict[str, Role])

    def open(self) -> list[BidiOutputEvent]:
        if self.response_id is not None:
            return []
        self.response_id = str(uuid.uuid4())
        return [BidiResponseStartEvent(response_id=self.response_id)]

    def stop_audio(self) -> list[BidiOutputEvent]:
        if self.audio_id is None:
            return []
        event = BidiAudioStopEvent(self.audio_id)
        self.audio_id = None
        return [event]

    def close(self) -> list[BidiOutputEvent]:
        if self.response_id is None:
            return []
        events = self.stop_audio()
        for transcript_id, role in list(self.transcripts.items()):
            if role == "assistant":
                events.append(BidiTranscriptStopEvent("assistant", content_id=transcript_id))
                del self.transcripts[transcript_id]
        events.append(BidiResponseStopEvent(self.response_id))
        self.response_id = None
        return events


class GeminiLiveInteractionsModel(BidiModel, AudioCapable):
    """``gemini-live-1`` or ``gemini-live-duplex-1`` over Live Interactions (WebSocket)."""

    def __init__(
        self,
        *,
        client_args: dict[str, Any] | None = None,
        voice: str | None = None,
        **model_config: Unpack[ModelConfig],
    ) -> None:
        super().__init__()
        self._config = ModelConfig(**model_config)
        self._voice = voice
        self._client = genai.Client(**(client_args or {}))
        # 16 kHz 16-bit mono PCM in, 24 kHz out (https://aistudio.google.com/docs/live-api/live-interactions).
        self._audio = AudioConfig(
            input=AudioStreamConfig(sample_rate=16000, channels=1, format="pcm"),
            output=AudioStreamConfig(sample_rate=24000, channels=1, format="pcm"),
        )
        self._context: Any = None
        self._session: Any = None
        self._interaction_id: str | None = None
        self._connection_id: str | None = None
        self._keepalive: asyncio.Task[None] | None = None
        self._last_audio = 0.0
        self._tool_names: dict[str, str] = {}
        # Duplex reports cumulative usage on interaction.status_update; Strands' BidiUsageEvent carries additions.
        self._usage = (0, 0, 0)

    @override
    def update_config(self, **model_config: Any) -> None:
        self._config.update(cast(ModelConfig, model_config))

    @override
    def get_config(self) -> ModelConfig:
        return self._config

    @override
    def get_audio_config(self) -> AudioConfig:
        return self._audio

    @property
    def duplex(self) -> bool:
        return self._config["model_id"] == DUPLEX

    @override
    async def start(
        self,
        system_prompt: str | None = None,
        tools: list[ToolSpec] | None = None,
        messages: Messages | None = None,
        **kwargs: Any,
    ) -> None:
        if self._connection_id:
            raise RuntimeError("model already started | call stop before starting again")
        params = self._config.get("params") or {}
        generation: dict[str, Any] = {"audio_config": {"input_stream": "audio/pcm;rate=16000"}}
        if self._voice is not None:
            generation["speech_config"] = [{"voice": self._voice}]
        request: dict[str, Any] = {
            "model": self._config["model_id"],
            "store": False,
            **params,
            "generation_config": generation | params.get("generation_config", {}),
        }
        if system_prompt:
            request["system_instruction"] = system_prompt
        if tools:
            request["tools"] = [
                {
                    "type": "function",
                    "name": spec["name"],
                    "description": spec["description"],
                    "parameters": spec["inputSchema"]["json"],
                }
                for spec in tools
            ]
        steps = [
            {
                "type": "model_output" if message["role"] == "assistant" else "user_input",
                "content": [{"type": "text", "text": block["text"]} for block in message["content"] if "text" in block],
            }
            for message in messages or []
        ]
        if steps := [step for step in steps if step["content"]]:
            request["input"] = steps
            request["input_mode"] = "silent"
        try:
            interaction = await self._client.aio.interactions.create(**request, api_version=API_VERSION)
        except Exception as error:
            if _is_rate_limit(error):
                raise ModelThrottledException(str(error)) from error
            raise
        interaction_id = getattr(interaction, "id", None)
        if not isinstance(interaction_id, str) or not interaction_id:
            raise RuntimeError("Gemini Live interaction was not created")
        self._usage = (0, 0, 0)
        await self._connect(interaction_id)

    async def _connect(self, interaction_id: str) -> None:
        self._interaction_id = interaction_id
        self._context = self._client.aio.interactions.connect(interaction_id, api_version=API_VERSION)
        self._session = await self._context.__aenter__()
        self._connection_id = str(uuid.uuid4())
        if self.duplex:
            task = asyncio.create_task(self._send_silence(self._session))
            task.add_done_callback(self._log_keepalive_error)
            self._keepalive = task

    @staticmethod
    def _log_keepalive_error(task: asyncio.Task[None]) -> None:
        if task.cancelled():
            return
        error = task.exception()
        if error is not None:
            logger.warning("Gemini Live Duplex silence keepalive failed: %s", error, exc_info=error)

    async def _send_silence(self, session: Any) -> None:
        loop = asyncio.get_running_loop()
        while True:
            await asyncio.sleep(SILENCE_EVERY_S)
            if loop.time() - self._last_audio >= SILENCE_EVERY_S:
                await session.send({"event_type": "input.audio.append", "data": SILENCE})

    @override
    async def receive(self) -> AsyncGenerator[BidiOutputEvent, None]:
        if not self._connection_id:
            raise RuntimeError("model not started | call start before receiving")
        yield BidiConnectionStartEvent(connection_id=self._connection_id, model=self._config["model_id"])
        session, turn = self._session, _Turn()
        async for event in session.receive():
            for output in self._convert(event, turn):
                yield output

    def _convert(self, event: Any, turn: _Turn) -> list[BidiOutputEvent]:
        kind = event.event_type
        if kind == "interaction.requires_reconnection":
            raise ConnectionTimeoutError(kind, interaction_id=self._interaction_id)
        if kind == "error":
            error = event.error
            raise RuntimeError(f"code=<{error and error.code}> | {error and error.message}")
        if kind == "output.audio.append" and event.data:
            events = turn.open()
            if turn.audio_id is None:
                turn.audio_id = str(uuid.uuid4())
                events.append(BidiAudioStartEvent(turn.audio_id))
            events.append(BidiAudioDeltaEvent(audio=event.data, content_id=turn.audio_id, **self._audio["output"]))
            return events
        if kind == "output.audio.stop":
            return turn.stop_audio()
        if kind == "output.transcript.start":
            role = "user" if event.source == "user" else "assistant"
            turn.transcripts[event.transcript_id] = role
            events = turn.open() if role == "assistant" else []
            return [*events, BidiTranscriptStartEvent(role, content_id=event.transcript_id)]
        if kind == "output.transcript.delta" and event.transcription_type != "interim" and event.text:
            role = turn.transcripts.get(event.transcript_id)
            if role is None:
                return []
            return [BidiTranscriptDeltaEvent(delta=event.text, role=role, content_id=event.transcript_id)]
        if kind == "output.transcript.stop":
            role = turn.transcripts.pop(event.transcript_id, None)
            return [] if role is None else [BidiTranscriptStopEvent(role, content_id=event.transcript_id)]
        if kind == "function_call":
            self._tool_names[event.call_id] = event.name
            tool_use = ToolUse(toolUseId=event.call_id, name=event.name, input=event.arguments or {})
            return [*turn.open(), BidiToolUseBlocksEvent([tool_use])]
        if kind == "output.interrupted":
            return [BidiBargeInEvent(), *turn.stop_audio()]
        if kind in ("interaction.completed", "interaction.cancelled", "interaction.canceled") or (
            kind == "interaction.status_update" and event.status in ("failed", "cancelled", "completed")
        ):
            raise ConnectionError(f"Gemini Live interaction ended: {kind} {getattr(event, 'status', '')}".strip())
        if kind == "interaction.status_update" and event.status == "idle":
            return [*self._usage_event(event.usage), *turn.close()]
        return []

    def _usage_event(self, usage: Any) -> list[BidiOutputEvent]:
        if usage is None:
            return []
        totals = (usage.total_input_tokens or 0, usage.total_output_tokens or 0, usage.total_tokens or 0)
        added = tuple(now - before for now, before in zip(totals, self._usage))
        self._usage = totals
        if not any(added):
            return []
        return [BidiUsageEvent(input_tokens=added[0], output_tokens=added[1], total_tokens=added[2])]

    @override
    async def send(self, content: BidiMessage | BidiContentDelta) -> None:
        if not self._connection_id:
            raise RuntimeError("model not started | call start before sending")
        if isinstance(content, AudioDelta):
            audio = content.source.get("bytes")
            if audio is None:
                raise ValueError("audio source must contain bytes for Gemini Live")
            self._last_audio = asyncio.get_running_loop().time()
            await self._session.send({"event_type": "input.audio.append", "data": base64.b64encode(audio).decode("ascii")})
            return
        turn: list[dict[str, str]] = []
        for block in content.content:
            if isinstance(block, ToolResultBlock):
                await self._session.send(self._function_result(block))
            elif isinstance(block, TextBlock):
                if self.duplex:
                    raise ValueError("gemini-live-duplex-1 takes no mid-session text turns")
                turn.append({"type": "text", "text": block.text})
            else:
                image = block.source.get("bytes")
                if image is None:
                    raise ValueError("image source must contain bytes for Gemini Live")
                data = base64.b64encode(image).decode("ascii")
                if self.duplex:
                    if block.format != "jpeg":
                        raise ValueError("gemini-live-duplex-1 takes JPEG video frames only")
                    await self._session.send({"event_type": "input.video.append", "mime_type": "image/jpeg", "data": data})
                else:
                    turn.append({"type": "image", "mime_type": f"image/{block.format}", "data": data})
        if turn:
            await self._session.send({"event_type": "input", "content": turn})

    def _function_result(self, block: ToolResultBlock) -> dict[str, Any]:
        content = block.content
        name = self._tool_names.pop(block.tool_use_id, "")
        if content and all("text" in item or "json" in item for item in content):
            return {
                "event_type": "function_result",
                "call_id": block.tool_use_id,
                "name": name,
                "is_error": block.status == "error",
                "result": dict(content[0]) if len(content) == 1 else {"result": list(content)},
            }
        subcontent: list[interactions.FunctionResultSubcontentParam] = []
        for item in content:
            if "text" in item:
                subcontent.append({"type": "text", "text": str(item["text"])})
                continue
            if "json" in item:
                subcontent.append({"type": "text", "text": json.dumps(item["json"], default=str)})
                continue
            converted: dict[str, Any] | None = None
            for media_kind in ("image", "document", "video", "audio"):
                if media_kind in item:
                    converted = _media_to_subcontent(media_kind, item[media_kind])
                    break
            if converted is not None:
                subcontent.append(cast(interactions.FunctionResultSubcontentParam, converted))
            else:
                subcontent.append({"type": "text", "text": json.dumps(item, default=str)})
        return {
            "event_type": "function_result",
            "call_id": block.tool_use_id,
            "name": name,
            "is_error": block.status == "error",
            "result": subcontent,
        }

    async def _close(self, end: bool) -> None:
        if self._keepalive is not None:
            task, self._keepalive = self._keepalive, None
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                try:
                    await task
                except Exception:
                    logger.warning("Gemini Live Duplex silence keepalive exited with error", exc_info=True)
        session, context = self._session, self._context
        self._session = self._context = None
        self._connection_id = None
        if session is not None and end:
            await session.cancel()
        if context is not None:
            await context.__aexit__(None, None, None)

    @override
    async def stop(self) -> None:
        """End the interaction on Google's side (``interaction.cancel``), so it frees the session slot."""
        await self._close(end=True)
        self._interaction_id = None
        self._tool_names.clear()

    async def restart(
        self,
        system_prompt: str | None = None,
        tools: list[ToolSpec] | None = None,
        messages: Messages | None = None,
        **restart_kwargs: Any,
    ) -> None:
        """Reconnect to the same interaction id after ``interaction.requires_reconnection``.

        Google: "wait for the current connection to close cleanly or call ``session.detach()``, then open a fresh
        connection to the same ``interaction.id``" (live-interactions, Reconnection).
        """
        interaction_id = restart_kwargs.pop("interaction_id", None) or self._interaction_id
        await self._close(end=False)
        if interaction_id is None:
            await self.start(system_prompt, tools, messages, **restart_kwargs)
        else:
            await self._connect(interaction_id)
