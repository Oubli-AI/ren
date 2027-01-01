"""Vibe's studio: pictures, clips, songs, sounds, speech and voices, kept in the user's library. The user picks the model
that makes each one from its provider's own list (`studio_models.py`), and the studio asks that provider for it directly.

Gemini, on the Gemini API key (`GEMINI_API_KEY`) with google-genai as its docs show it:
- Lyria RealTime is Oubli's own `LiveMusicSession` (`live_music.py`), which the phone's Vibe page drives over `/vibe/music`
  (`endpoints/vibe.py`); a take is kept from its recorder.
- Lyria songs are the Interactions API call below; the lyrics come back with the song.
- Voice design is `voices.create` with a description (https://ai.google.dev/gemini-api/docs/voice-design), and speech
  is `interactions.create` with a built-in or designed voice (https://ai.google.dev/gemini-api/docs/speech-generation).

Pictures (Nano Banana), clips (Gemini Omni, Google's gemini-omni-flash-api skill) and songs (Lyria) from Google are one
direct `interactions.create` call each, as Google's docs and skills write it. A change to something made is the same call
with `previous_interaction_id`, so the model keeps working on its own result. Every picture, clip or sound the model
returns is kept (a layered picture comes back as several pictures). A clip goes in and comes out through Google's Files
API, and is waited for until it is ready (https://aistudio.google.com/docs/omni#retrieving-videos-with-an-uri). Genie
worlds (Google's genie-4-live-world skill) are made here and played in the browser: `world()` makes the interaction and
its short-lived token, and the page connects to it itself.

ElevenLabs, on `ELEVENLABS_TOOLS_API_KEY` (its tools only; the ElevenLabs agents aren't involved): voice design
(`text_to_voice.design`, then `text_to_voice.create` from its first preview), speech (`text_to_speech`), music
(`music.compose`) and sound effects (`text_to_sound_effects`); pictures and clips on its Flows models
(`flows.image.create_and_wait`, `flows.video.create_and_wait`, the SDK's own wait), conversations between voices
(`text_to_dialogue`), a recording re-spoken in another voice (`speech_to_speech`), a voice cleaned of its background
(`audio_isolation`), a song split into stems (`music.separate_stems`) and music scored to a clip (`music.video_to_music`).

Grok, on `XAI_API_KEY`: pictures and clips with xAI's SDK (`image.sample`, `video.generate`, which waits for the clip
itself; https://docs.grok.com/developers/model-capabilities/imagine).

NVIDIA, on `NVIDIA_NIM_API_KEY`: pictures from the models it serves, one request each
(https://docs.api.nvidia.com/nim/reference/visual-models-apis).

What is made is kept under `<SESSION_STORAGE_DIR>/vibe/<user>/`: the audio and a JSON record beside it. The agents get the same
studio as tools (`VibeTools`), so what they make shows in Vibe too.
"""

import asyncio
import base64
import json
import mimetypes
import re
import shutil
import uuid
from collections.abc import AsyncIterator, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from elevenlabs import DialogueInput
from elevenlabs.types.image_generation_request import ImageGenerationRequest
from elevenlabs.types.video_generation_request import VideoGenerationRequest
from google.genai.interactions import Interaction
from google.genai.types import FileState
from pydantic import BaseModel, TypeAdapter
from strands import tool
from strands.types.tools import AgentTool

from agent.api.core import config
from agent.api.core.provider_clients import shared_http_client
from agent.api.core.studio_models import DEFAULTS, NVIDIA_IMAGES, Provider, Speaker, elevenlabs, gemini

Kind = Literal["music", "song", "sound", "speech", "voice", "image", "video", "dialogue", "stems", "isolated"]
#: What the library keeps: what the studio makes, and the podcasts and round tables the Vibe agent makes, which a Squad run
#: plays and holds the live room for; Deepgram speaks a podcast and LiveKit holds a round table.
Kept = Kind | Literal["podcast", "round_table"]
Maker = Provider | Literal["deepgram", "livekit"]

LIBRARY = config.SESSION_STORAGE_DIR / "vibe"
#: What ElevenLabs returns, as Oubli's batch music keeps it.
ELEVENLABS_FORMAT = "mp3_44100_128"
USER = re.compile(r"[A-Za-z0-9_-]{1,64}")


class Item(BaseModel):
    """One thing made in Vibe."""

    id: str
    kind: Kept
    provider: Maker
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
    #: The Squad run that plays a podcast and holds a round table's live room.
    run: str | None = None


class Voice(BaseModel):
    """A voice the studio can speak in."""

    id: str
    name: str
    provider: Speaker
    description: str = ""
    gender: str = ""
    accent: str = ""
    #: True for a voice the user designed; Gemini Live speaks only Google's built-in voices.
    designed: bool = False
    preview_url: str | None = None


def folder(user: str) -> Path:
    if not USER.fullmatch(user):
        raise ValueError("Unknown user")
    path = LIBRARY / user
    path.mkdir(parents=True, exist_ok=True)
    return path


def keep(user: str, kind: Kept, provider: Maker, prompt: str, title: str, audio: bytes, mime: str, voice: str | None = None,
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


async def speech(provider: Speaker, text: str, voice: str, style: str = "", model: str = "") -> tuple[bytes, str]:
    """[text] spoken in [voice]: a WAV from Gemini, an MP3 from ElevenLabs."""
    model = model or DEFAULTS[provider]["speech"]
    if provider == "elevenlabs":
        spoken = elevenlabs().text_to_speech.convert(voice_id=voice, text=text, model_id=model, output_format=ELEVENLABS_FORMAT)
        return await joined(spoken), "audio/mpeg"
    interaction = await gemini().aio.interactions.create(
        model=model,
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


def _part(user: str, item: str, *takes: str) -> dict[str, str]:
    """A library item as an Interactions API content block, its bytes inline, for a model that [takes] its type."""
    path, record = audio(user, item)
    kind = record.mime.split("/")[0]
    if kind not in takes:
        raise ValueError(f"{record.title} can't be given to this model.")
    return {"type": kind, "data": base64.b64encode(path.read_bytes()).decode(), "mime_type": record.mime}


async def _download(url: str) -> bytes:
    return (await shared_http_client().get(url)).raise_for_status().content


#: What Google's answer holds when it names no type (https://aistudio.google.com/docs/image-generation#output-format,
#: https://aistudio.google.com/docs/omni#rest-response-schema, https://aistudio.google.com/docs/music-generation#parse-response).
GOOGLE_TYPES: dict[Kind, str] = {"image": "image/jpeg", "video": "video/mp4", "song": "audio/mpeg"}


async def _ready(file: str) -> None:
    """Waits for a clip in Google's Files API, asking as often as Google's page does
    (https://aistudio.google.com/docs/omni#retrieving-videos-with-an-uri)."""
    while (found := await gemini().aio.files.get(name=file)).state != FileState.ACTIVE:
        if found.state == FileState.FAILED:
            raise RuntimeError("Google couldn't get the clip ready.")
        await asyncio.sleep(5)


async def _for_google(user: str, item: str) -> dict[str, str]:
    """A library item for one of Google's models: a clip by its address in the Files API
    (https://aistudio.google.com/docs/omni#edit-your-own-videos), a picture or a recording inline."""
    path, record = audio(user, item)
    if not record.mime.startswith("video/"):
        return _part(user, item, "image", "audio")
    clip = await gemini().aio.files.upload(file=path, config={"mime_type": record.mime})
    await _ready(clip.name or "")
    return {"type": "video", "uri": clip.uri or "", "mime_type": record.mime}


async def _google(user: str, kind: Kind, model: str, prompt: str, title: str, references: Sequence[str], source: str,
                  options: dict[str, Any]) -> list[Item]:
    """One `interactions.create` call; changing a Google-made item continues its interaction."""
    previous = None
    inputs: list[str] = list(references)
    if source:
        _, made = audio(user, source)
        if made.interaction and made.model == model:
            previous = made.interaction
        else:
            inputs.insert(0, source)
    content = [await _for_google(user, item) for item in inputs]
    content.append({"type": "text", "text": prompt})
    asked: dict[str, Any] = {"model": model, "input": content, "stream": False}
    if previous:
        asked["previous_interaction_id"] = previous
    # A song asks for no format, so Lyria also writes its lyrics (an audio-only format leaves them out).
    if kind != "song":
        # A clip over 4 MB is only handed over by its address.
        asked["response_format"] = {"type": kind, **({"delivery": "uri"} if kind == "video" else {}), **options}
    interaction = await gemini().aio.interactions.create(**asked)
    if not isinstance(interaction, Interaction):
        raise RuntimeError("Google returned no interaction.")
    outputs = [
        item
        for step in interaction.steps or []
        if step.type == "model_output"
        for item in step.content or []
        if item.type == "image" or item.type == "video" or item.type == "audio"
    ]
    if not outputs:
        raise RuntimeError(f"{model} made nothing ({interaction.status}). {interaction.output_text or ''}".strip())
    kept = []
    for output in outputs:
        if output.uri:
            await _ready(output.uri)
            data = await gemini().aio.files.download(file=output.uri)
        else:
            data = base64.b64decode(output.data or "")
        kept.append(keep(user, kind, "gemini", prompt, title, data, output.mime_type or GOOGLE_TYPES[kind],
                         model=model, interaction=interaction.id, source=source or None, text=interaction.output_text or ""))
    return kept


async def _flows(user: str, kind: Kind, model: str, prompt: str, title: str, references: Sequence[str], source: str,
                 options: dict[str, Any]) -> list[Item]:
    """An ElevenLabs Flows picture or clip; the SDK's `create_and_wait` waits as the server asks."""
    aurora, veo = model.startswith("creatify-aurora"), model.startswith("veo-")
    takes = ("image", "audio") if aurora else ("image",) if kind == "image" or veo else ("image", "video", "audio")
    given: dict[str, list[dict[str, Any]]] = {family: [] for family in takes}
    for item in ([source] if source else []) + list(references):
        part = _part(user, item, *takes)
        given[part["type"]].append({"type": "inline_base64", "content_base64": part["data"], "mime_type": part["mime_type"]})
    request: dict[str, Any] = {"model_id": model, **options}
    if aurora:
        # It takes no words: the person in the picture says the recording.
        if not given["image"] or not given["audio"]:
            raise ValueError("This model makes a picture talk. In the Library, use a picture and a recording as references first.")
        request |= {"image": given["image"][0], "audio": given["audio"][0]}
    else:
        if veo:
            given["image"] = [{"image": picture, "role": "subject"} for picture in given["image"]]
        request |= {"prompt": prompt, **{f"{family}s": items for family, items in given.items() if items}}
    client = elevenlabs()
    if kind == "image":
        done = await client.flows.image.create_and_wait(request=TypeAdapter(ImageGenerationRequest).validate_python(request))
    else:
        done = await client.flows.video.create_and_wait(request=TypeAdapter(VideoGenerationRequest).validate_python(request))
    if done.status != "completed":
        raise RuntimeError(f"ElevenLabs couldn't make it: {done.error_message}")
    return [keep(user, kind, "elevenlabs", prompt, title, await _download(done.content_url), done.content_mime_type, model=model, source=source or None)]


async def _grok(user: str, kind: Kind, model: str, prompt: str, title: str, references: Sequence[str], source: str,
                options: dict[str, Any]) -> list[Item]:
    """A Grok picture or clip. One picture is the one to change, or the clip's first frame; several are references, and a clip
    is the one to change."""
    # config.py turns the SDK's tracing off, which the SDK reads as it is imported.
    from xai_sdk import AsyncClient

    takes = ("image",) if kind == "image" else ("image", "video")
    given: dict[str, list[str]] = {family: [] for family in takes}
    for item in ([source] if source else []) + list(references):
        part = _part(user, item, *takes)
        given[part["type"]].append(f"data:{part['mime_type']};base64,{part['data']}")
    if len(given["image"]) == 1:
        options["image_url"] = given["image"][0]
    elif given["image"]:
        options["image_urls" if kind == "image" else "reference_image_urls"] = given["image"]
    if clips := given.get("video"):
        options["video_url"] = clips[0]
    async with AsyncClient(api_key=config.XAI_API_KEY) as client:
        if kind == "image":
            picture = await client.image.sample(prompt, model, image_format="base64", **options)
            if not picture.respect_moderation:
                raise RuntimeError("Grok's filter stopped this picture.")
            made, mime = await picture.image, "image/jpeg"
        else:
            clip = await client.video.generate(prompt, model, **options)
            made, mime = await _download(clip.url), "video/mp4"
    return [keep(user, kind, "xai", prompt, title, made, mime, model=model, source=source or None)]


class _Picture(BaseModel):
    base64: str
    finishReason: str


class _Pictures(BaseModel):
    artifacts: list[_Picture]


async def _nvidia(user: str, kind: Kind, model: str, prompt: str, title: str, references: Sequence[str], source: str,
                  options: dict[str, Any]) -> list[Item]:
    """A picture from a model NVIDIA hosts, which there takes only words."""
    if source or references:
        raise ValueError("NVIDIA's models take only words. Take the picture out, or pick another model.")
    headers = {"Authorization": f"Bearer {config.NVIDIA_NIM_API_KEY}", "Accept": "application/json"}
    answer = await shared_http_client().post(NVIDIA_IMAGES + model, headers=headers, json={"prompt": prompt, **options})
    if answer.is_error:
        raise RuntimeError(f"NVIDIA answered {answer.status_code}: {answer.text}")
    made = _Pictures.model_validate_json(answer.content).artifacts[0]
    if made.finishReason != "SUCCESS":
        raise RuntimeError(f"{model} made nothing: {made.finishReason}")
    return [keep(user, kind, "nim", prompt, title, base64.b64decode(made.base64), "image/jpeg", model=model)]


#: Who makes a picture, a clip or a song from a prompt and library items, by provider and kind.
MAKERS = {
    ("gemini", "image"): _google, ("gemini", "video"): _google, ("gemini", "song"): _google,
    ("elevenlabs", "image"): _flows, ("elevenlabs", "video"): _flows,
    ("nim", "image"): _nvidia,
    ("xai", "image"): _grok, ("xai", "video"): _grok,
}


async def make(user: str, kind: Kind, provider: Provider, prompt: str, title: str = "", voice: str = "", style: str = "",
               seconds: float | None = None, *, model: str = "", references: Sequence[str] = (), source: str = "",
               options: dict[str, Any] | None = None) -> list[Item]:
    """Makes [kind] from [prompt] with [provider]'s [model] and keeps all of it, newest first.

    [source] is a library item to change: Google continues its own interaction (or takes the item as input), Grok and an
    ElevenLabs picture or clip model work from it, ElevenLabs re-speaks it in [voice] (speech), cleans it (isolated),
    splits it (stems) or scores it (a song from a clip). [references] are library items the model works from; [options] go
    to the model as its own fields (Google's `response_format`, the others' request), and for a dialogue carry its `lines`
    of voice and text."""
    if provider == "gemini" and (kind in ("sound", "dialogue", "stems", "isolated") or (kind == "speech" and source)):
        provider = "elevenlabs"  # Only ElevenLabs makes these; the agents' tool says gemini unless told otherwise.
    model = model or DEFAULTS[provider].get(kind, "")
    options = dict(options or {})
    maker = MAKERS.get((provider, kind))
    if maker:
        if not model:
            raise ValueError("Pick a model.")
        return await maker(user, kind, model, prompt, title, references, source, options)
    if provider == "nim" or provider == "xai":
        raise ValueError("This provider doesn't make that.")
    if kind == "dialogue":
        lines = [DialogueInput(voice_id=line["voice"], text=line["text"]) for line in options.get("lines", [])]
        if not lines:
            raise ValueError("Write the lines and pick a voice for each.")
        spoken = elevenlabs().text_to_dialogue.convert(inputs=lines, model_id=model, output_format=ELEVENLABS_FORMAT)
        return [keep(user, kind, "elevenlabs", prompt or "\n".join(line.text for line in lines), title, await joined(spoken), "audio/mpeg", model=model)]
    if kind in ("stems", "isolated") or (kind in ("speech", "song") and source):
        if not source:
            raise ValueError("Pick what to work on.")
        path, record = audio(user, source)
        file = (record.title, path.read_bytes(), record.mime)
        client = elevenlabs()
        if kind == "stems":
            made, mime = client.music.separate_stems(file=file, output_format=ELEVENLABS_FORMAT), "application/zip"
        elif kind == "isolated":
            made, mime = client.audio_isolation.convert(audio=file), "audio/mpeg"
        elif kind == "speech":
            if not voice:
                raise ValueError("Pick a voice to speak in.")
            made, mime = client.speech_to_speech.convert(voice_id=voice, audio=file, output_format=ELEVENLABS_FORMAT), "audio/mpeg"
        else:
            made, mime = client.music.video_to_music(videos=[file], description=prompt or None, model_id=model, output_format=ELEVENLABS_FORMAT), "audio/mpeg"
        return [keep(user, kind, "elevenlabs", prompt, title or record.title, await joined(made), mime, voice or None, source=source,
                     model=model if kind == "song" else None)]
    return [await create(user, kind, provider, model, prompt, title, voice, style, seconds)]


async def create(user: str, kind: Kind, provider: Speaker, model: str, prompt: str, title: str, voice: str, style: str, seconds: float | None) -> Item:
    """Makes [kind] from [prompt] alone and keeps it. Speech speaks [prompt] in [voice]."""
    if not prompt.strip():
        raise ValueError("Describe what to make.")
    if kind == "speech":
        if not voice:
            raise ValueError("Pick a voice to speak in.")
        spoken, mime = await speech(provider, prompt, voice, style, model)
        return keep(user, kind, provider, prompt, title, spoken, mime, voice, model=model)
    if kind == "voice" and provider == "gemini":
        made = await gemini().aio.voices.create(
            store=True,
            voice={"type": "prompted", "model": model, "display_name": title.strip() or prompt.strip()[:40], "prompted": {"input": prompt}},
        )
        if not made.id or made.sample_audio is None:
            raise RuntimeError("Gemini designed no voice.")
        return keep(user, kind, provider, prompt, made.display_name or title, base64.b64decode(made.sample_audio.data), made.sample_audio.mime_type, made.id, model=model)
    if kind == "voice":
        client = elevenlabs()
        design = await client.text_to_voice.design(voice_description=prompt, model_id=model, auto_generate_text=True)
        preview = design.previews[0]
        name = title.strip() or prompt.strip()[:40]
        saved = await client.text_to_voice.create(voice_name=name, voice_description=prompt, generated_voice_id=preview.generated_voice_id)
        return keep(user, kind, provider, prompt, name, base64.b64decode(preview.audio_base_64), preview.media_type, saved.voice_id, model=model)
    if kind == "song":
        length = None if seconds is None else int(seconds * 1000)
        composed = elevenlabs().music.compose(prompt=prompt, music_length_ms=length, model_id=model, output_format=ELEVENLABS_FORMAT)
        return keep(user, kind, provider, prompt, title, await joined(composed), "audio/mpeg", model=model)
    if kind == "sound":
        sound = elevenlabs().text_to_sound_effects.convert(text=prompt, duration_seconds=seconds, model_id=model, output_format=ELEVENLABS_FORMAT)
        return keep(user, kind, provider, prompt, title, await joined(sound), "audio/mpeg", model=model)
    raise ValueError("Live music is made on the music stream, not here.")


async def world(user: str, prompt: str, picture: str = "", model: str = "") -> dict[str, str]:
    """A Genie world for the page to play: the interaction and its short-lived token (Google's genie-4-live-world
    skill: the key never reaches the browser). The page sends `world_setup` with [prompt] and [picture] itself."""
    folder(user)
    client = gemini()
    interaction = await client.aio.interactions.create(model=model or DEFAULTS["gemini"]["world"])
    try:
        token = await client.aio.interactions.auth_tokens.create(interaction.id)
    except Exception:
        await client.aio.interactions.cancel(interaction.id)
        raise
    return {"interactionId": interaction.id, "authToken": token.auth_token or "", "prompt": prompt, "picture": picture}


async def voices(provider: Speaker, user: str) -> list[Voice]:
    """The voices [provider] speaks in, the user's designed ones first."""
    designed = {item.voice: item for item in library(user) if item.kind == "voice" and item.provider == provider and item.voice}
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
        return self._report(items)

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
        return json.dumps([item.model_dump() for item in library(self.user)])
