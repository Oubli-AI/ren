"""Vibe's studio: pictures, clips, songs, sounds, speech and voices made with Gemini and ElevenLabs, kept in the user's library.

Gemini, on the Gemini API key (`GEMINI_API_KEY`) with google-genai as its docs show it:
- Lyria RealTime is Oubli's own `LiveMusicSession` (`live_music.py`), which the phone's Vibe page drives over `/vibe/music`
  (`endpoints/vibe.py`); a take is kept from its recorder.
- Lyria songs are the Interactions API call below; the lyrics come back with the song.
- Voice design is `voices.create` with a description (https://ai.google.dev/gemini-api/docs/voice-design), and speech
  is `interactions.create` on `gemini-3.8-flash-tts` with a built-in or designed voice
  (https://ai.google.dev/gemini-api/docs/speech-generation).

Pictures, clips and songs from Google are one direct `interactions.create` call each, as Google's docs and skills write
it: Nano Banana 3 (`gemini-nano-banana-3`) for pictures, Gemini Omni Flash (`gemini-omni-1.2-flash`, Google's
gemini-omni-flash-api skill) for clips, Lyria (`lyria-4`, `lyria-3.5`, `lyria-3-clip-preview`) for songs. A change to
something made is the same call with `previous_interaction_id`, so the model keeps working on its own result. Every
picture, clip or sound the model returns is kept (a layered picture comes back as several pictures); `delivery: "uri"`
results come down with `files.download`, as Google's skill does. Genie 4 worlds (`models/genie-4`, Google's
genie-4-live-world skill) are made here and played in the browser: `world()` makes the interaction and its short-lived
token, and the page connects to it itself.

ElevenLabs, on `ELEVENLABS_TOOLS_API_KEY` (its tools only; the ElevenLabs agents aren't involved): voice design
(`text_to_voice.design`, then `text_to_voice.create` from its first preview), speech (`text_to_speech`), music
(`music.compose`) and sound effects (`text_to_sound_effects`); pictures and clips on its Flows models
(`flows.image.create_and_wait`, `flows.video.create_and_wait`, the SDK's own wait), conversations between voices
(`text_to_dialogue`), a recording re-spoken in another voice (`speech_to_speech`), a voice cleaned of its background
(`audio_isolation`), a song split into stems (`music.separate_stems`) and music scored to a clip (`music.video_to_music`).

What is made is kept under `<SESSION_STORAGE_DIR>/vibe/<user>/`: the audio and a JSON record beside it. The agents get the same
studio as tools (`VibeTools`), so what they make shows in Vibe too.
"""

import asyncio
import base64
import json
import mimetypes
import os
import re
import shutil
import typing
import uuid
from collections.abc import AsyncIterator, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal
from weakref import WeakKeyDictionary

import httpx
from elevenlabs import AsyncElevenLabs, DialogueInput
from elevenlabs.types.image_generation_request import ImageGenerationRequest
from elevenlabs.types.video_generation_request import VideoGenerationRequest
from google import genai
from google.genai import types
from google.genai.interactions import Interaction
from pydantic import BaseModel, TypeAdapter
from strands import tool
from strands.types.tools import AgentTool

from agent.api.core import config
Kind = Literal["music", "song", "sound", "speech", "voice", "image", "video", "dialogue", "stems", "isolated"]
Provider = Literal["gemini", "elevenlabs"]

LIBRARY = config.SESSION_STORAGE_DIR / "vibe"
TTS_MODEL = "gemini-3.8-flash-tts"
ELEVENLABS_TTS_MODEL = "eleven_v3"
ELEVENLABS_VOICE_MODEL = "eleven_ttv_v3"
#: What ElevenLabs returns, as Oubli's batch music keeps it.
ELEVENLABS_FORMAT = "mp3_44100_128"
USER = re.compile(r"[A-Za-z0-9_-]{1,64}")
#: Google's models for what Vibe makes, first the one Vibe starts on.
GOOGLE_MODELS: dict[str, tuple[str, ...]] = {
    "image": ("gemini-nano-banana-3",),
    "video": ("gemini-omni-1.2-flash",),
    "song": ("lyria-3.5", "lyria-4", "lyria-3-clip-preview"),
}
GENIE = "models/genie-4"


def _model_ids(request: Any) -> list[str]:
    """The model ids an ElevenLabs Flows request union names, as the SDK lists them."""
    union = typing.get_args(request)[0]
    return [typing.get_args(variant.model_fields["model_id"].annotation)[0] for variant in typing.get_args(union)]


#: ElevenLabs' Flows models, as its SDK lists them.
ELEVENLABS_MODELS: dict[str, list[str]] = {
    "image": _model_ids(ImageGenerationRequest),
    "video": _model_ids(VideoGenerationRequest),
}


class Item(BaseModel):
    """One thing made in Vibe."""

    id: str
    kind: Kind
    provider: Provider
    title: str
    prompt: str
    mime: str
    created_at: str
    #: The voice a voice item made, or the one speech was spoken in.
    voice: str | None = None
    #: The model that made it, and Google's interaction for it, which a change continues.
    model: str | None = None
    interaction: str | None = None
    #: The item this one was made from.
    source: str | None = None
    #: What the model said with it: a song's lyrics.
    text: str = ""


class Voice(BaseModel):
    """A voice the studio can speak in."""

    id: str
    name: str
    provider: Provider
    description: str = ""
    gender: str = ""
    accent: str = ""
    #: True for a voice the user designed; Gemini Live speaks only Google's built-in voices.
    designed: bool = False
    preview_url: str | None = None


_GEMINI_CLIENTS: WeakKeyDictionary[httpx.AsyncClient, genai.Client] = WeakKeyDictionary()
_ELEVENLABS_CLIENTS: WeakKeyDictionary[httpx.AsyncClient, tuple[str, AsyncElevenLabs]] = WeakKeyDictionary()


def gemini() -> genai.Client:
    """One client per shared httpx pool (avoids closed-loop clients while reusing connections)."""
    from agent.api.core.provider_clients import shared_http_client

    http = shared_http_client()
    client = _GEMINI_CLIENTS.get(http)
    if client is None:
        client = genai.Client(
            api_key=config.GEMINI_API_KEY,
            http_options=types.HttpOptions(api_version="v1beta", httpx_async_client=http),
        )
        _GEMINI_CLIENTS[http] = client
    return client


def elevenlabs() -> AsyncElevenLabs:
    from agent.api.core.provider_clients import shared_http_client

    key = os.environ.get("ELEVENLABS_TOOLS_API_KEY")
    if not key:
        raise RuntimeError("ElevenLabs isn't set up on the server: ELEVENLABS_TOOLS_API_KEY is missing.")
    http = shared_http_client()
    cached = _ELEVENLABS_CLIENTS.get(http)
    if cached is not None and cached[0] == key:
        return cached[1]
    client = AsyncElevenLabs(api_key=key, httpx_client=http)
    _ELEVENLABS_CLIENTS[http] = (key, client)
    return client


def folder(user: str) -> Path:
    if not USER.fullmatch(user):
        raise ValueError("Unknown user")
    path = LIBRARY / user
    path.mkdir(parents=True, exist_ok=True)
    return path


def keep(user: str, kind: Kind, provider: Provider, prompt: str, title: str, audio: bytes, mime: str, voice: str | None = None,
         **made: str | None) -> Item:
    """Adds [audio] (or a picture, a clip, a zip of stems) to the user's library; [made] fills the item's other fields."""
    item = Item(
        id=uuid.uuid4().hex,
        kind=kind,
        provider=provider,
        title=title.strip() or prompt.strip()[:60] or kind.capitalize(),
        prompt=prompt,
        mime=mime,
        created_at=datetime.now(timezone.utc).isoformat(),
        voice=voice,
        **{key: value for key, value in made.items() if value is not None},
    )
    path = folder(user)
    (path / item.id).write_bytes(audio)
    (path / f"{item.id}.json").write_text(item.model_dump_json())
    return item


def library(user: str) -> list[Item]:
    """The user's library, newest first."""
    items = [Item.model_validate_json(path.read_text()) for path in folder(user).glob("*.json")]
    return sorted(items, key=lambda item: item.created_at, reverse=True)


def audio(user: str, item: str) -> tuple[Path, Item]:
    record = folder(user) / f"{item}.json"
    if not USER.fullmatch(item) or not record.exists():
        raise FileNotFoundError(item)
    return folder(user) / item, Item.model_validate_json(record.read_text())


def forget(user: str, item: str) -> None:
    path, _ = audio(user, item)
    path.unlink()
    (folder(user) / f"{item}.json").unlink()


async def joined(chunks: AsyncIterator[bytes]) -> bytes:
    return b"".join([chunk async for chunk in chunks])


async def speech(provider: Provider, text: str, voice: str, style: str = "") -> tuple[bytes, str]:
    """[text] spoken in [voice]: a WAV from Gemini, an MP3 from ElevenLabs."""
    if provider == "elevenlabs":
        spoken = elevenlabs().text_to_speech.convert(voice_id=voice, text=text, model_id=ELEVENLABS_TTS_MODEL, output_format=ELEVENLABS_FORMAT)
        return await joined(spoken), "audio/mpeg"
    interaction = await gemini().aio.interactions.create(
        model=TTS_MODEL,
        input=[{"type": "user_input", "content": [{"type": "text", "text": text, "annotations": [{"type": "speech_metadata", "style": style}] if style else []}]}],
        response_format={"type": "audio"},
        generation_config={"speech_config": [{"voice": voice}]},
        stream=False,
    )
    output = interaction.output_audio if isinstance(interaction, Interaction) else None
    if output is None or not output.data:
        raise RuntimeError("Gemini returned no audio.")
    return base64.b64decode(output.data), output.mime_type or "audio/wav"


def kind_of(mime: str) -> Kind:
    """What an uploaded file is in the library."""
    return "image" if mime.startswith("image/") else "video" if mime.startswith("video/") else "song"


def upload(user: str, name: str, data: bytes, mime: str) -> Item:
    """Keeps a file the user brought, to make from or to change."""
    return keep(user, kind_of(mime), "gemini", "", name, data, mime)


def _part(user: str, item: str) -> dict[str, str]:
    """A library item as an Interactions API content block, its bytes inline."""
    path, record = audio(user, item)
    kind = record.mime.split("/")[0]
    if kind not in ("image", "video", "audio"):
        raise ValueError(f"{record.title} can't be given to the model.")
    return {"type": kind, "data": base64.b64encode(path.read_bytes()).decode(), "mime_type": record.mime}


async def _google(user: str, kind: Kind, model: str, prompt: str, title: str, references: Sequence[str], source: str,
                  options: dict[str, Any]) -> list[Item]:
    """One `interactions.create` call; changing a Google-made item continues its interaction."""
    previous = None
    inputs: list[str] = list(references)
    if source:
        _, made = await asyncio.to_thread(audio, user, source)
        if made.interaction and made.model == model:
            previous = made.interaction
        else:
            inputs.insert(0, source)
    content: list[dict[str, str]] = list(await asyncio.gather(*(asyncio.to_thread(_part, user, item) for item in inputs))) if inputs else []
    content.append({"type": "text", "text": prompt})
    asked: dict[str, Any] = {"model": model, "input": content, "stream": False}
    if previous:
        asked["previous_interaction_id"] = previous
    # A song asks for no format, so Lyria also writes its lyrics (an audio-only format leaves them out).
    if kind != "song":
        # Google's gemini-omni-flash-api skill asks for a clip by uri and downloads it with files.download.
        asked["response_format"] = {"type": kind, **({"delivery": "uri"} if kind == "video" else {}), **options}
    interaction = await gemini().aio.interactions.create(**asked)
    if not isinstance(interaction, Interaction):
        raise RuntimeError("Google returned no interaction.")
    outputs = [
        item
        for step in interaction.steps or []
        if step.type == "model_output"
        for item in getattr(step, "content", None) or []
        if item.type in ("image", "video", "audio")
    ]
    if not outputs:
        raise RuntimeError(f"{model} made nothing ({interaction.status}): {interaction.output_text or 'the prompt may have been filtered'}")
    kept = []
    for output in outputs:
        data = base64.b64decode(output.data) if output.data else await gemini().aio.files.download(file=output.uri)
        kept.append(await asyncio.to_thread(
            keep, user, kind, "gemini", prompt, title, data,
            output.mime_type or mimetypes.guess_type(output.uri or "")[0] or "",
            model=model, interaction=interaction.id, source=source or None, text=interaction.output_text or "",
        ))
    return kept


def _reference(user: str, item: str) -> dict[str, str]:
    """A library item as an ElevenLabs Flows reference, its bytes inline."""
    path, record = audio(user, item)
    return {"type": "inline_base64", "content_base64": base64.b64encode(path.read_bytes()).decode(), "mime_type": record.mime}


async def _flows(user: str, kind: Literal["image", "video"], model: str, prompt: str, title: str, references: Sequence[str],
                 source: str, options: dict[str, Any]) -> list[Item]:
    """An ElevenLabs Flows picture or clip; the SDK's `create_and_wait` waits as the server asks."""
    from agent.api.core.provider_clients import shared_http_client

    ref_ids = ([source] if source else []) + list(references)
    pictures = list(await asyncio.gather(*(asyncio.to_thread(_reference, user, item) for item in ref_ids))) if ref_ids else []
    request: dict[str, Any] = {"model_id": model, "prompt": prompt, **options}
    if pictures:
        request["images"] = pictures
    client = elevenlabs()
    if kind == "image":
        done = await client.flows.image.create_and_wait(request=TypeAdapter(ImageGenerationRequest).validate_python(request))
    else:
        done = await client.flows.video.create_and_wait(request=TypeAdapter(VideoGenerationRequest).validate_python(request))
    if done.status != "completed":
        raise RuntimeError(f"ElevenLabs couldn't make it: {done.error_message}")
    fetched = await shared_http_client().get(done.content_url)
    fetched.raise_for_status()
    return [await asyncio.to_thread(
        keep, user, kind, "elevenlabs", prompt, title, fetched.content, done.content_mime_type, model=model, source=source or None
    )]


async def make(user: str, kind: Kind, provider: Provider, prompt: str, title: str = "", voice: str = "", style: str = "",
               seconds: float | None = None, *, model: str = "", references: Sequence[str] = (), source: str = "",
               options: dict[str, Any] | None = None) -> list[Item]:
    """Makes [kind] from [prompt] with [provider] and keeps all of it, newest first.

    [source] is a library item to change: Google continues its own interaction (or takes the item as input), ElevenLabs
    re-speaks it in [voice] (speech), cleans it (isolated), splits it (stems) or scores it (a song from a clip).
    [references] are library items the model works from; [options] go to the model as its own fields (Google's
    `response_format`, an ElevenLabs Flows model's request), and for a dialogue carry its `lines` of voice and text."""
    options = dict(options or {})
    if kind in ("image", "video") and provider == "gemini":
        return await _google(user, kind, model or GOOGLE_MODELS[kind][0], prompt, title, references, source, options)
    if kind in ("image", "video"):
        if not model:
            raise ValueError("Pick an ElevenLabs model.")
        return await _flows(user, kind, model, prompt, title, references, source, options)
    if kind == "song" and provider == "gemini":
        return await _google(user, kind, model or GOOGLE_MODELS["song"][0], prompt, title, references, source, options)
    client = elevenlabs()
    if kind == "dialogue":
        lines = [DialogueInput(voice_id=line["voice"], text=line["text"]) for line in options.get("lines", [])]
        if not lines:
            raise ValueError("Write the lines and pick a voice for each.")
        spoken = client.text_to_dialogue.convert(inputs=lines, output_format=ELEVENLABS_FORMAT)
        return [await asyncio.to_thread(
            keep, user, kind, "elevenlabs", prompt or "\n".join(line.text for line in lines), title, await joined(spoken), "audio/mpeg"
        )]
    if kind in ("stems", "isolated") or (kind in ("speech", "song") and source):
        if not source:
            raise ValueError("Pick what to work on.")
        path, record = await asyncio.to_thread(audio, user, source)
        file = (record.title, await asyncio.to_thread(path.read_bytes), record.mime)
        if kind == "stems":
            made, mime = client.music.separate_stems(file=file, output_format=ELEVENLABS_FORMAT), "application/zip"
        elif kind == "isolated":
            made, mime = client.audio_isolation.convert(audio=file), "audio/mpeg"
        elif kind == "speech":
            if not voice:
                raise ValueError("Pick a voice to speak in.")
            made, mime = client.speech_to_speech.convert(voice_id=voice, audio=file, output_format=ELEVENLABS_FORMAT), "audio/mpeg"
        else:
            made, mime = client.music.video_to_music(videos=[file], description=prompt or None, output_format=ELEVENLABS_FORMAT), "audio/mpeg"
        return [await asyncio.to_thread(
            keep, user, kind, "elevenlabs", prompt, title or record.title, await joined(made), mime, voice or None, source=source
        )]
    return [await create(user, kind, provider, prompt, title, voice, style, seconds)]


async def create(user: str, kind: Kind, provider: Provider, prompt: str, title: str = "", voice: str = "", style: str = "", seconds: float | None = None) -> Item:
    """Makes [kind] from [prompt] with [provider] and keeps it. Speech speaks [prompt] in [voice]."""
    if not prompt.strip():
        raise ValueError("Describe what to make.")
    if kind == "speech":
        if not voice:
            raise ValueError("Pick a voice to speak in.")
        spoken, mime = await speech(provider, prompt, voice, style)
        return await asyncio.to_thread(keep, user, kind, provider, prompt, title, spoken, mime, voice)
    if kind == "voice" and provider == "gemini":
        made = await gemini().aio.voices.create(
            store=True,
            voice={"type": "prompted", "model": TTS_MODEL, "display_name": title.strip() or prompt.strip()[:40], "prompted": {"input": prompt}},
        )
        if not made.id or made.sample_audio is None:
            raise RuntimeError("Gemini designed no voice.")
        return await asyncio.to_thread(
            keep, user, kind, provider, prompt, made.display_name or title,
            base64.b64decode(made.sample_audio.data), made.sample_audio.mime_type, made.id,
        )
    if kind == "voice":
        client = elevenlabs()
        design = await client.text_to_voice.design(voice_description=prompt, model_id=ELEVENLABS_VOICE_MODEL, auto_generate_text=True)
        preview = design.previews[0]
        name = title.strip() or prompt.strip()[:40]
        saved = await client.text_to_voice.create(voice_name=name, voice_description=prompt, generated_voice_id=preview.generated_voice_id)
        return await asyncio.to_thread(
            keep, user, kind, provider, prompt, name, base64.b64decode(preview.audio_base_64), preview.media_type, saved.voice_id
        )
    if kind == "song" and provider == "gemini":
        return (await _google(user, kind, GOOGLE_MODELS["song"][0], prompt, title, (), "", {}))[0]
    if kind == "song":
        length = None if seconds is None else int(seconds * 1000)
        composed = elevenlabs().music.compose(prompt=prompt, music_length_ms=length, output_format=ELEVENLABS_FORMAT)
        return await asyncio.to_thread(keep, user, kind, provider, prompt, title, await joined(composed), "audio/mpeg")
    if kind == "sound":
        sound = elevenlabs().text_to_sound_effects.convert(text=prompt, duration_seconds=seconds, output_format=ELEVENLABS_FORMAT)
        return await asyncio.to_thread(keep, user, kind, "elevenlabs", prompt, title, await joined(sound), "audio/mpeg")
    raise ValueError("Live music is made on the music stream, not here.")


async def world(user: str, prompt: str, picture: str = "") -> dict[str, str]:
    """A Genie 4 world for the page to play: the interaction and its short-lived token (Google's genie-4-live-world
    skill: the key never reaches the browser). The page sends `world_setup` with [prompt] and [picture] itself."""
    await asyncio.to_thread(folder, user)
    client = gemini()
    interaction = await client.aio.interactions.create(model=GENIE)
    try:
        token = await client.aio.interactions.auth_tokens.create(interaction.id)
    except Exception:
        await client.aio.interactions.cancel(interaction.id)
        raise
    return {"interactionId": interaction.id, "authToken": token.auth_token or "", "prompt": prompt, "picture": picture}


async def voices(provider: Provider, user: str) -> list[Voice]:
    """The voices [provider] speaks in, the user's designed ones first."""
    designed = {item.voice: item for item in await asyncio.to_thread(library, user) if item.kind == "voice" and item.provider == provider and item.voice}
    if provider == "elevenlabs":
        found = await elevenlabs().voices.search(page_size=100)
        listed = [
            Voice(
                id=voice.voice_id,
                name=voice.name or voice.voice_id,
                provider=provider,
                description=voice.description or "",
                gender=(voice.labels or {}).get("gender") or "",
                accent=(voice.labels or {}).get("accent") or "",
                designed=voice.voice_id in designed,
                preview_url=voice.preview_url,
            )
            for voice in found.voices
        ]
    else:
        # The 30 studio voices Gemini Live also speaks are the catalogue's voices with a bare name for an id ("kore");
        # the Extended Voice Library's ids carry their language ("en-us-arlo"). A designed voice is listed from the
        # user's library, since the API lists every voice designed on the project.
        catalogue = await gemini().aio.voices.list(page_size=1000, language_code=["en-US"], type_=["prebuilt"])
        listed = [
            Voice(id=item.voice, name=item.title, provider=provider, description=item.prompt, designed=True)
            for item in designed.values()
            if item.voice
        ] + [
            # Named as the speech and Live docs name them ("Kore"), which is what Live's voice_name takes.
            Voice(
                id=voice.display_name or voice.id,
                name=voice.display_name or voice.id,
                provider=provider,
                description=voice.description or "",
                gender=voice.gender or "",
                accent=voice.accent or "",
            )
            for voice in catalogue.voices or []
            if voice.id and "-" not in voice.id
        ]
    return sorted(listed, key=lambda voice: not voice.designed)


class VibeTools:
    """The studio as the agents' tools, for one user; what they make is kept in that user's Vibe library. With a
    [project] (the Vibe agent's workspace), what is made is also copied into its `assets/` folder for the game to use."""

    def __init__(self, user: str, project: Path | None = None) -> None:
        self.user = user
        self.project = project

    @property
    def tools(self) -> list[AgentTool]:
        return [self.vibe_create, self.vibe_voices, self.vibe_library]

    def _report(self, items: list[Item]) -> str:
        made = []
        for item in items:
            record = item.model_dump()
            if self.project is not None:
                path, _ = audio(self.user, item.id)
                target = self.project / "assets" / f"{item.id}{mimetypes.guess_extension(item.mime) or ''}"
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                record["project_file"] = str(target)
            made.append(record)
        return f"Made and kept in Vibe: {json.dumps(made)}"

    @tool
    async def vibe_create(
        self,
        kind: Literal["image", "video", "song", "sound", "speech", "voice", "dialogue", "stems", "isolated"],
        prompt: str,
        provider: Literal["gemini", "elevenlabs"] = "gemini",
        title: str = "",
        model: str = "",
        source: str = "",
        references: list[str] | None = None,
        voice: str = "",
        style: str = "",
        seconds: float = 0,
        lines: list[dict[str, str]] | None = None,
        options: dict[str, Any] | None = None,
    ) -> str:
        """Make a picture, a clip, a song, a sound or speech for the user and keep it in their Vibe library. To change
        something already made, pass its library id as source and say only what changes.

        Args:
            kind: image (Gemini's Nano Banana 3, or an ElevenLabs image model), video (Gemini Omni Flash, 3-15 s with
                sound, or an ElevenLabs video model), song (Lyria: lyria-3.5, lyria-4, which can change one part of a
                song it made, or lyria-3-clip-preview; or ElevenLabs Music, which with a video source scores it),
                sound (an ElevenLabs sound effect), speech (prompt spoken in voice; with an audio source, ElevenLabs
                re-speaks the recording in voice), voice (design a voice from a description), dialogue (ElevenLabs:
                lines spoken by several voices), stems (ElevenLabs splits the source song into stems, a zip),
                isolated (ElevenLabs cleans the source recording of its background).
            prompt: What to make or what to change.
            provider: gemini or elevenlabs.
            title: A title for the library.
            model: The model; empty for Gemini's default. ElevenLabs images and videos need one of its Flows models.
            source: A library id to change, re-speak, clean, split or score.
            references: Library ids the model works from (pictures of a character, a style, a first frame).
            voice: For speech, a voice id from vibe_voices of the same provider.
            style: For Gemini speech, how to say it, such as "whispered" or "cheerful".
            seconds: For an ElevenLabs song or sound, its length; 0 lets the model choose.
            lines: For dialogue, each line as {"voice": <ElevenLabs voice id>, "text": <what is said>}.
            options: The model's own output fields: for a Google image aspect_ratio ("4:5"), image_size ("2K") or
                background ("transparent"); for a Google video aspect_ratio ("16:9" or "9:16"), duration ("8s") or
                resolution ("1080p").
        """
        settings = dict(options or {})
        if lines:
            settings["lines"] = lines
        items = await make(self.user, kind, provider, prompt, title, voice, style, seconds or None, model=model,
                           references=references or (), source=source, options=settings)
        return await asyncio.to_thread(self._report, items)

    @tool
    async def vibe_voices(self, provider: Literal["gemini", "elevenlabs"] = "gemini") -> str:
        """The voices speech can use with a provider, the user's designed voices first.

        Args:
            provider: gemini or elevenlabs.
        """
        return json.dumps([voice.model_dump() for voice in await voices(provider, self.user)])

    @tool
    async def vibe_library(self) -> str:
        """What the user has made in Vibe, newest first."""
        return json.dumps([item.model_dump() for item in await asyncio.to_thread(library, self.user)])
