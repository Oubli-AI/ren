"""The models Vibe's studio (``studio.py``) makes each kind of thing with, read from every provider when Vibe's prompt box
asks for them (``GET /vibe/models``), and the providers' clients.

- Google: ``models.list`` on the Gemini API key. An entry has a name and no word of what its model makes
  (https://aistudio.google.com/api-reference/models/list-models), so the name tells (``GOOGLE_NAMES``).
- ElevenLabs: ``GET /v1/models`` for the models that speak (https://elevenlabs.io/docs/api-reference/models/list). The API has no
  list of its picture, clip, music, sound and voice design models: those are the ones the requests in its SDK take.
- NVIDIA: ``/v1/models`` leaves its picture models out. Its API reference names them
  (https://docs.api.nvidia.com/nim/reference/visual-models-apis), so they are named here too (``NVIDIA_MODELS``).
- Grok: ``GET /v1/image-generation-models`` and ``/v1/video-generation-models``
  (https://docs.grok.com/developers/rest-api-reference/inference/models); xAI's SDK has no call for the second.
"""

import asyncio
import logging
import os
import re
from collections.abc import Awaitable, Callable
from functools import cache
from typing import Any, Literal, get_args

from elevenlabs import AsyncElevenLabs, MusicModelId, SfxModelId
from elevenlabs.text_to_voice import VoiceDesignRequestModelModelId
from elevenlabs.types.image_generation_request import ImageGenerationRequest
from elevenlabs.types.video_generation_request import VideoGenerationRequest
from google import genai
from pydantic import BaseModel

from agent.api.core import config
from agent.api.core.live_interactions import DUPLEX
from agent.api.core.provider_clients import shared_http_client

logger = logging.getLogger(__name__)

Provider = Literal["gemini", "elevenlabs", "nim", "xai"]
#: The providers with voices; the others make pictures and clips.
Speaker = Literal["gemini", "elevenlabs"]
#: What Vibe's prompt box offers to make with a provider's model; ``play`` is the live conversation Play Oubli opens.
ModelKind = Literal["world", "image", "video", "song", "sound", "speech", "voice", "dialogue", "play"]

#: The model that makes a kind when none is picked. Vibe's lists start on Google's.
DEFAULTS: dict[Provider, dict[str, str]] = {
    # Lyria 4 is the one that can change a song it made (https://aistudio.google.com/docs/music-generation#limitations).
    "gemini": {"world": "genie-4", "image": "gemini-nano-banana-3", "video": "gemini-omni-1.2-flash", "song": "lyria-4",
               "speech": "gemini-3.8-flash-tts", "voice": "gemini-3.8-flash-tts"},
    # ElevenLabs switches its own defaults for songs and sounds off on January 31 and March 1, 2027, and asks callers to name
    # these (https://elevenlabs.io/docs/overview/models#deprecated-models).
    "elevenlabs": {"song": "music_v2_5", "sound": "eleven_text_to_sound_v3", "speech": "eleven_v3", "voice": "eleven_ttv_v3",
                   "dialogue": "eleven_v3"},
    "nim": {},
    "xai": {},
}

#: What each of Google's models makes, by its name. `interactions.create` takes them all but the 2.5 speech previews
#: (`…-preview-tts`), and only the 3.8 speech models design a voice (https://aistudio.google.com/docs/voice-design).
GOOGLE_NAMES: dict[ModelKind, str] = {
    "world": r"^genie-",
    "image": r"^gemini-.*(banana|-image)",
    "video": r"^gemini-omni-",
    "song": r"^lyria-(?!realtime)",
    "speech": r"(?<!-preview)-tts",
    "voice": r"^gemini-3\.8-.*-tts",
    "play": f"^{DUPLEX}$",
}
#: The models that speak a dialogue (https://elevenlabs.io/docs/overview/capabilities/text-to-dialogue).
DIALOGUE_MODELS = ("eleven_v4", "eleven_v3")

#: Where NVIDIA serves a picture model, by its name, and the ones its API reference lists that it hasn't retired, as each
#: one's page writes it (https://build.nvidia.com/black-forest-labs/flux-3-image-klein,
#: https://build.nvidia.com/black-forest-labs/flux_2-klein-4b).
NVIDIA_IMAGES = "https://ai.api.nvidia.com/v1/genai/"
NVIDIA_MODELS = ("black-forest-labs/flux-3-image-klein", "black-forest-labs/flux.2-klein-4b")
XAI_API = "https://api.grok.com/v1"


class Model(BaseModel):
    """A provider's model for one of Vibe's kinds."""

    provider: Provider
    id: str
    #: The provider's own name for it; empty when it gives none.
    name: str = ""


class Models(BaseModel):
    """One kind's models, first the one Vibe starts on, and why a provider's list couldn't be read."""

    models: list[Model]
    errors: dict[Provider, str]


Listed = dict[ModelKind, list[Model]]


@cache
def gemini() -> genai.Client:
    """One client for the service: a client closes its connections when it is collected, mid-request for a temporary one."""
    return genai.Client(api_key=config.GEMINI_API_KEY, http_options={"api_version": "v1beta"})


@cache
def elevenlabs() -> AsyncElevenLabs:
    key = os.environ.get("ELEVENLABS_TOOLS_API_KEY")
    if not key:
        raise RuntimeError("ElevenLabs isn't set up on the server: ELEVENLABS_TOOLS_API_KEY is missing.")
    return AsyncElevenLabs(api_key=key)


def _flows_models(request: Any) -> list[str]:
    """The model ids an ElevenLabs Flows request union names, as the SDK lists them."""
    union = get_args(request)[0]
    return [get_args(variant.model_fields["model_id"].annotation)[0] for variant in get_args(union)]


def _named_models(ids: Any) -> list[str]:
    """The ids one of the SDK's model types names, newest first."""
    return list(reversed(get_args(get_args(ids)[0])))


async def _google() -> Listed:
    listed: Listed = {kind: [] for kind in GOOGLE_NAMES}
    async for entry in await gemini().aio.models.list():
        model = Model(provider="gemini", id=(entry.name or "").removeprefix("models/"), name=entry.display_name or "")
        for kind, name in GOOGLE_NAMES.items():
            if re.search(name, model.id):
                listed[kind].append(model)
    return listed


async def _elevenlabs_requests() -> Listed:
    named: dict[ModelKind, list[str]] = {
        "image": _flows_models(ImageGenerationRequest),
        "video": _flows_models(VideoGenerationRequest),
        "song": _named_models(MusicModelId),
        "sound": _named_models(SfxModelId),
        "voice": _named_models(VoiceDesignRequestModelModelId),
    }
    return {kind: [Model(provider="elevenlabs", id=model) for model in models] for kind, models in named.items()}


async def _elevenlabs_speech() -> Listed:
    speech = [Model(provider="elevenlabs", id=model.model_id, name=model.name or "")
              for model in await elevenlabs().models.list() if model.can_do_text_to_speech]
    return {"speech": speech, "dialogue": [model for model in speech if model.id in DIALOGUE_MODELS]}


async def _nvidia() -> Listed:
    return {"image": [Model(provider="nim", id=model) for model in NVIDIA_MODELS]}


class _GrokModel(BaseModel):
    id: str


class _GrokModels(BaseModel):
    models: list[_GrokModel]


async def _grok() -> Listed:
    async def listed(kind: Literal["image", "video"]) -> list[Model]:
        answer = await shared_http_client().get(f"{XAI_API}/{kind}-generation-models", headers={"Authorization": f"Bearer {config.XAI_API_KEY}"})
        return [Model(provider="xai", id=model.id) for model in _GrokModels.model_validate_json(answer.raise_for_status().content).models]

    images, videos = await asyncio.gather(listed("image"), listed("video"))
    return {"image": images, "video": videos}


#: Each list, the kinds it holds, and how it is read.
LISTS: tuple[tuple[Provider, tuple[ModelKind, ...], Callable[[], Awaitable[Listed]]], ...] = (
    ("gemini", tuple(GOOGLE_NAMES), _google),
    ("elevenlabs", ("image", "video", "song", "sound", "voice"), _elevenlabs_requests),
    ("elevenlabs", ("speech", "dialogue"), _elevenlabs_speech),
    ("nim", ("image",), _nvidia),
    ("xai", ("image", "video"), _grok),
)


async def models() -> dict[ModelKind, Models]:
    """Every kind's models from the providers set up on the server, all asked at the same time."""
    keys: dict[Provider, str | None] = {"gemini": config.GEMINI_API_KEY, "elevenlabs": os.environ.get("ELEVENLABS_TOOLS_API_KEY"),
                                        "nim": config.NVIDIA_NIM_API_KEY, "xai": config.XAI_API_KEY}
    asked = [entry for entry in LISTS if keys[entry[0]]]
    every: dict[ModelKind, Models] = {kind: Models(models=[], errors={}) for kind in get_args(ModelKind)}
    answers = await asyncio.gather(*(read() for _, _, read in asked), return_exceptions=True)
    for (provider, kinds, _), answer in zip(asked, answers, strict=True):
        # One provider's outage must not hide the others.
        if isinstance(answer, Exception):
            logger.warning("%s model list failed: %s", provider, answer)
            for kind in kinds:
                every[kind].errors[provider] = f"Model list failed: {answer}"
        elif isinstance(answer, BaseException):
            raise answer
        else:
            for kind, found in answer.items():
                every[kind].models.extend(found)
    for kind, listed in every.items():
        listed.models.sort(key=lambda model: (model.provider, model.id) != ("gemini", DEFAULTS["gemini"].get(kind)))
    return every
