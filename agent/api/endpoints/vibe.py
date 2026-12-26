"""Vibe's studio (``core/studio.py``) for the Vibe pages: the user's library, what to make or change in it, files the
user brings, the models, the voices, Genie 4 worlds, a typed reply read aloud in Oubli's voice, and Lyria RealTime on
Oubli's own music session."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel

from agent.api.core import studio, studio_models
from agent.api.core.live_music import LiveMusicSession, validate_config, validate_prompts

router = APIRouter(prefix="/vibe")


class SpeakRequest(BaseModel):
    """Read a finished text reply aloud in the Vibe voice the user chose."""

    voice_provider: studio.Speaker = "gemini"
    voice: str
    text: str


@router.post("/speak")
async def vibe_speak(body: SpeakRequest) -> Response:
    try:
        spoken, mime = await studio.speech(body.voice_provider, body.text, body.voice)
        return Response(content=spoken, media_type=mime)
    except Exception as error:
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


class Make(BaseModel):
    """What Vibe asks the studio to make from a prompt."""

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
async def vibe_change(change: Change) -> list[studio.Item]:
    try:
        return await studio.make(change.user_id, change.kind, change.provider, change.prompt, change.title, change.voice,
                                 change.style, change.seconds, model=change.model, references=change.references,
                                 source=change.source, options=change.options)
    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(400, str(error)) from error
    except Exception as error:
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


@router.post("/upload")
async def vibe_upload(user_id: Annotated[str, Form()], file: Annotated[UploadFile, File()]) -> studio.Item:
    try:
        return studio.upload(user_id, file.filename or "Upload", await file.read(), file.content_type or "application/octet-stream")
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.get("/models")
async def vibe_models() -> dict[str, studio_models.Models | dict[str, list[str]]]:
    """The models that make each kind, as every provider lists them. `gemini` and `elevenlabs` hold the ids of theirs as the
    apps installed before the prompt box asked what to make read them."""
    every = await studio_models.models()
    return {**every, **{provider: {kind: [model.id for model in every[kind].models if model.provider == provider] for kind in ("image", "video", "song")}
                        for provider in ("gemini", "elevenlabs")}}


class World(BaseModel):
    user_id: str
    prompt: str
    picture: str = ""
    model: str = ""


@router.post("/world")
async def vibe_world(world: World) -> dict[str, str]:
    try:
        return await studio.world(world.user_id, world.prompt, world.picture, world.model)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    except Exception as error:
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


@router.get("/library")
async def vibe_library(user_id: str) -> list[studio.Item]:
    return studio.library(user_id)


@router.post("/library")
async def vibe_make(make: Make) -> studio.Item:
    try:
        return (await studio.make(make.user_id, make.kind, make.provider, make.prompt, make.title, make.voice, make.style, make.seconds))[0]
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    except Exception as error:
        # The provider's own refusal (a quota, a key, a filtered prompt), as it said it.
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


@router.get("/library/{item}")
async def vibe_audio(user_id: str, item: str) -> FileResponse:
    try:
        path, record = studio.audio(user_id, item)
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(404, "Not in the library") from error
    return FileResponse(path, media_type=record.mime)


@router.delete("/library/{item}")
async def vibe_forget(user_id: str, item: str) -> None:
    try:
        studio.forget(user_id, item)
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(404, "Not in the library") from error


@router.get("/voices")
async def vibe_voices(user_id: str, provider: studio.Speaker) -> list[studio.Voice]:
    try:
        return await studio.voices(provider, user_id)
    except Exception as error:
        raise HTTPException(502, f"{type(error).__name__}: {error}") from error


@router.websocket("/music")
async def vibe_music(websocket: WebSocket, user_id: str) -> None:
    """Lyria RealTime for Vibe, on Oubli's own session: the page sends `{"prompts": [...]}`, `{"config": {...}}`,
    `{"action": "play" | "pause" | "stop" | "reset_context"}` or `{"save": <title>}` and gets Oubli's `music_*` frames,
    the audio as `music_audio_delta` (48 kHz stereo PCM16), and `{"type": "vibe_saved", "item": ...}` for a kept take."""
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
                    item = studio.keep(user_id, "music", "gemini", prompt, asked["save"], bytes(session.recorder.wav()), "audio/wav")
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
