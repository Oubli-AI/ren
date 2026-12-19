"""Vibe's studio (``core/studio.py``) for the Vibe pages: the user's library, what to make or change in it, files the
user brings, the models, the voices, Genie 4 worlds, a typed reply read aloud in Oubli's voice, and Lyria RealTime on
Oubli's own music session."""

from __future__ import annotations

import asyncio
from typing import Annotated, Any

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.requests import HTTPConnection

from agent.api.core import studio
from agent.api.core.live_music import LiveMusicSession, validate_config, validate_prompts
from agent.api.core.projects import credential_identity
from agent.api.core.server_pass import has_valid_pass, is_direct_loopback

router = APIRouter(prefix="/vibe")


async def _authorize_vibe(conn: HTTPConnection, claimed_user_id: str | None = None) -> str | None:
    auth = conn.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        identity = await credential_identity(auth, "")
        if claimed_user_id is not None and identity.user_id != claimed_user_id:
            raise HTTPException(403, "Credential belongs to another user")
        return identity.user_id
    if is_direct_loopback(conn) or has_valid_pass(conn, allow_call_token=False):
        return claimed_user_id
    raise HTTPException(401, "Authentication required")


class SpeakRequest(BaseModel):
    """Read a finished text reply aloud in the Vibe voice the user chose."""

    voice_provider: studio.Provider = "gemini"
    voice: str
    text: str


@router.post("/speak")
async def vibe_speak(body: SpeakRequest, request: Request) -> Response:
    await _authorize_vibe(request)
    try:
        spoken, mime = await studio.speech(body.voice_provider, body.text, body.voice)
        return Response(content=spoken, media_type=mime)
    except Exception as error:
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


class Make(BaseModel):
    """What Vibe asks the studio to make (`studio.create`)."""

    user_id: str
    kind: studio.Kind
    provider: studio.Provider
    prompt: str
    title: str = ""
    voice: str = ""
    style: str = ""
    seconds: float | None = None


class Change(Make):
    """What to make or change with every model and option (`studio.make`)."""

    model: str = ""
    references: list[str] = []
    source: str = ""
    options: dict[str, Any] = {}


@router.post("/make")
async def vibe_change(change: Change, request: Request) -> list[studio.Item]:
    owner = await _authorize_vibe(request, change.user_id)
    assert owner is not None
    try:
        return await studio.make(owner, change.kind, change.provider, change.prompt, change.title, change.voice,
                                 change.style, change.seconds, model=change.model, references=change.references,
                                 source=change.source, options=change.options)
    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(400, str(error)) from error
    except Exception as error:
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


@router.post("/upload")
async def vibe_upload(request: Request, user_id: Annotated[str, Form()], file: Annotated[UploadFile, File()]) -> studio.Item:
    owner = await _authorize_vibe(request, user_id)
    assert owner is not None
    data = await file.read()
    try:
        return await asyncio.to_thread(studio.upload, owner, file.filename or "Upload", data, file.content_type or "application/octet-stream")
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.get("/models")
async def vibe_models(request: Request) -> dict[str, dict[str, Any]]:
    """The models each provider makes pictures, clips and songs with."""
    await _authorize_vibe(request)
    return {"gemini": dict(studio.GOOGLE_MODELS), "elevenlabs": dict(studio.ELEVENLABS_MODELS)}


class World(BaseModel):
    user_id: str
    prompt: str
    picture: str = ""


@router.post("/world")
async def vibe_world(world: World, request: Request) -> dict[str, str]:
    owner = await _authorize_vibe(request, world.user_id)
    assert owner is not None
    try:
        return await studio.world(owner, world.prompt, world.picture)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    except Exception as error:
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


@router.get("/library")
async def vibe_library(user_id: str, request: Request) -> list[studio.Item]:
    owner = await _authorize_vibe(request, user_id)
    assert owner is not None
    return await asyncio.to_thread(studio.library, owner)


@router.post("/library")
async def vibe_make(make: Make, request: Request) -> studio.Item:
    owner = await _authorize_vibe(request, make.user_id)
    assert owner is not None
    try:
        return await studio.create(owner, make.kind, make.provider, make.prompt, make.title, make.voice, make.style, make.seconds)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    except Exception as error:
        # The provider's own refusal (a quota, a key, a filtered prompt), as it said it.
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


@router.get("/library/{item}")
async def vibe_audio(user_id: str, item: str, request: Request) -> FileResponse:
    owner = await _authorize_vibe(request, user_id)
    assert owner is not None
    try:
        path, record = await asyncio.to_thread(studio.audio, owner, item)
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(404, "Not in the library") from error
    return FileResponse(path, media_type=record.mime)


@router.delete("/library/{item}")
async def vibe_forget(user_id: str, item: str, request: Request) -> None:
    owner = await _authorize_vibe(request, user_id)
    assert owner is not None
    try:
        await asyncio.to_thread(studio.forget, owner, item)
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(404, "Not in the library") from error


@router.get("/voices")
async def vibe_voices(user_id: str, provider: studio.Provider, request: Request) -> list[studio.Voice]:
    owner = await _authorize_vibe(request, user_id)
    assert owner is not None
    try:
        return await studio.voices(provider, owner)
    except Exception as error:
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


@router.websocket("/music")
async def vibe_music(websocket: WebSocket, user_id: str) -> None:
    """Lyria RealTime for Vibe, on Oubli's own session: the page sends `{"prompts": [...]}`, `{"config": {...}}`,
    `{"action": "play" | "pause" | "stop" | "reset_context"}` or `{"save": <title>}` and gets Oubli's `music_*` frames,
    the audio as `music_audio_delta` (48 kHz stereo PCM16), and `{"type": "vibe_saved", "item": ...}` for a kept take."""
    try:
        owner = await _authorize_vibe(websocket, user_id)
    except HTTPException as exc:
        await websocket.close(code=1008, reason=str(exc.detail))
        return
    assert owner is not None
    await websocket.accept()
    session = LiveMusicSession(websocket.send_json)
    try:
        while True:
            asked = await websocket.receive_json()
            try:
                if "prompts" in asked:
                    await session.set_weighted_prompts(validate_prompts(asked["prompts"]))
                    # As music_set_weighted_prompts does: the first prompts on an idle stream play at once.
                    if session.playback == "idle":
                        await session.playback_control("play")
                elif "config" in asked:
                    await session.set_music_generation_config(validate_config(asked["config"]))
                elif "action" in asked:
                    await session.playback_control(asked["action"])
                elif "save" in asked:
                    prompt = ", ".join(prompt["text"] for prompt in session.prompts)
                    wav = await asyncio.to_thread(lambda: bytes(session.recorder.wav()))
                    item = await asyncio.to_thread(studio.keep, owner, "music", "gemini", prompt, asked["save"], wav, "audio/wav")
                    session.recorder.clear()
                    await websocket.send_json({"type": "vibe_saved", "item": item.model_dump()})
            except WebSocketDisconnect:
                raise
            except Exception as error:
                await websocket.send_json({"type": "music_error", "message": f"{type(error).__name__}: {error}"})
    except WebSocketDisconnect:
        pass
    finally:
        await session.close()
