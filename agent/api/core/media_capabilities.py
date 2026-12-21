"""Which inputs a lead model accepts, from each provider's own metadata, and whether it sees tool-result images.

``media_capability(provider, model_id)`` answers two questions for ``media_understanding.media_tools``:

1. ``inputs``: the media the model accepts (``image`` / ``video`` / ``audio`` / ``document``; text is implied).
2. ``tool_result_images``: whether an image returned in a tool result reaches this model natively, i.e. the
   model accepts images AND Ron's adapter for the provider carries tool-result images on the wire.

Sources, per provider (never guessed; anything not covered is "unknown" = text-only, and logged):

- **mistral**: ``GET https://api.mistral.ai/v1/models`` ``capabilities.vision`` / ``capabilities.audio``
  (installed ``mistralai/client/models/modelcapabilities.py:47,55``), matched on ``id`` and ``aliases``.
  Tool-result images: Strands' native ``MistralModel`` formatter drops tool-result images
  (``strands/models/mistral.py:218-222``), so ``tool_result_images`` is ``False`` (images go via
  ``understand_media`` as user-message chunks).
- **xai**: ``GET https://api.x.ai/v1/language-models`` ``input_modalities`` (the gRPC ``LanguageModel.input_modalities``
  in the installed ``xai_sdk/proto/v5/models_pb2.pyi:46``), matched on ``id`` and ``aliases``. Tool-result images:
  native ``strands_xai.xAIModel`` keeps only text/json of a tool result (``strands_xai/xai.py:661-670``), so
  ``tool_result_images`` is ``False`` (images go via ``understand_media``).
- **gemini**: the models list has no modality field (``supportedGenerationMethods`` etc. only; google-genai
  ``types.Model``), so the per-model "Supported data types → Inputs" of the official model pages
  (``https://aistudio.google.com/docs/models/<id>``, read 2026-11-07) are tabled below by exact id. Aliases
  (``gemini-flash-latest`` …) have no page and stay unknown. Tool-result images: "For Gemini 3 series models,
  you can include multimodal content in the function response parts"
  (https://aistudio.google.com/docs/function-calling?generate-content=true#multimodal); the SDK's
  ``GeminiModel._format_tool_result`` sends every tool-result image as ``FunctionResponse.parts``.
- **anthropic**: the installed SDK's ``ModelInfo`` has no capability field (``id, created_at, display_name, type``),
  so the ``supportedModels`` list of https://platform.claude.com/docs/en/build-with-claude/vision is used by exact
  id. Tool-result images are native (``strands/models/anthropic.py:253-266``; the doc counts "images nested inside
  ``tool_result`` content").
- **openai**: ``Model`` has only ``id, created, object, owned_by`` and no documented per-id table is wired here:
  unknown. (When known, tool-result images are native: ``function_call_output`` arrays,
  ``strands/models/openai_responses.py:805-817``.)
- **telnyx**: ``GET https://api.telnyx.com/v2/ai/openai/models`` ``data[].is_vision_supported``
  (https://developers.telnyx.com/api-reference/openai-chat/get-available-models-openai-compatible). Tool-result images
  are native ``function_call_output`` arrays (``strands/models/openai_responses.py:805-817``): live 2026-11-13,
  ``zai-org/GLM-5.3-Flash`` and ``deepseek-ai/DeepSeek-V4.1-Flash`` read them; ``RonTelnyxModel`` drops them for a
  model without vision (``openai/gpt-oss-120b`` fails the response on them).

Catalogues are fetched once per process and provider (a failed fetch is logged and retried on the next call).
"""
from __future__ import annotations

import asyncio
import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from agent.api.core import config as app_config

logger = logging.getLogger(__name__)

MISTRAL_MODELS_URL = "https://api.mistral.ai/v1/models"
XAI_LANGUAGE_MODELS_URL = "https://api.x.ai/v1/language-models"
TELNYX_MODELS_URL = f"{app_config.TELNYX_INFERENCE_BASE_URL}/models"
DEEPSEEK_MODELS_URL = f"{app_config.DEEPSEEK_BASE_URL.rstrip('/')}/models"
GEMINI_MODEL_DOCS = "https://aistudio.google.com/docs/models/"
GEMINI_MULTIMODAL_FUNCTION_RESPONSES = "https://aistudio.google.com/docs/function-calling?generate-content=true#multimodal"
ANTHROPIC_VISION_DOCS = "https://platform.claude.com/docs/en/build-with-claude/vision"

#: Transport for catalogue requests; ``None`` is the network. Tests set an ``httpx.MockTransport``.
HTTP_TRANSPORT: httpx.BaseTransport | None = None

_ALL = frozenset({"image", "video", "audio", "document"})
_IMAGE_VIDEO_AUDIO = frozenset({"image", "video", "audio"})

#: "Supported data types → Inputs" of each official Gemini model page (GEMINI_MODEL_DOCS + id), exact ids.
GEMINI_INPUTS: dict[str, frozenset[str]] = {
    # "Text, Image, Video, Audio, and PDF"
    **{model: _ALL for model in (
        "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite",
        "gemini-3.1-pro-preview", "gemini-3.1-flash-lite", "gemini-3.1-flash-lite-preview", "gemini-3-flash-preview",
        "gemini-4-hydrogen", "gemini-4-argon",
    )},
    # Documented as a separate endpoint of Gemini 3.1 Pro Preview (gemini-3.1-pro-preview#gemini-31-pro-preview-customtools).
    "gemini-3.1-pro-preview-customtools": _ALL,
    "gemini-2.5-pro": _ALL,                                   # "Audio, images, video, text, and PDF"
    "gemini-2.5-flash": _IMAGE_VIDEO_AUDIO,                   # "Text, images, video, audio"
    "gemini-2.5-flash-lite": _ALL,                            # "Text, image, video, audio, PDF"
    "gemini-robotics-er-2-preview": _IMAGE_VIDEO_AUDIO,       # "Text, images, video, audio"
    **{model: frozenset({"image", "video", "document"}) for model in (  # "Text, Image, Video, and PDF"
        "gemini-nano-banana-2.1", "gemini-3.1-flash-image", "gemini-3.1-flash-lite-image")},
    "gemini-3-pro-image": frozenset({"image"}),              # "Image and Text"
    "gemini-2.5-flash-image": frozenset({"image"}),          # "Image and Text"
    **{model: frozenset() for model in (                      # "Text"
        "gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview",
        "gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts")},
    "gemini-omni-1.2-flash": frozenset({"image", "video"}),  # "Text, Image, Video (...)"
    "gemini-omni-1.1-flash": frozenset({"image", "video"}),
    "gemini-3.5-transcribe": frozenset({"audio"}),           # "Audio (up to 1 hour)"
    "gemini-2.5-computer-use-preview-10-2025": frozenset({"image"}),  # "Image, text"
    "antigravity-preview-05-2026": frozenset({"image"}),     # "Text, Image"
    "antigravity-preview-09-2026": frozenset({"image"}),
    **{model: _ALL for model in (                             # "Text, Image, PDF, Audio, Video"
        "deep-research-pro-preview-12-2025", "deep-research-preview-04-2026", "deep-research-max-preview-04-2026")},
}

#: ``supportedModels`` of ANTHROPIC_VISION_DOCS (image input; tool_result images are documented there too).
ANTHROPIC_VISION_MODELS = frozenset({
    "claude-fable-5-1", "claude-mythos-5-1", "claude-fable-5", "claude-mythos-5", "claude-mythos-preview",
    "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-sonnet-5", "claude-haiku-5-5",
    "claude-haiku-4-5-20251001", "claude-opus-4-8", "claude-opus-4-7", "claude-opus-4-6", "claude-sonnet-4-6",
    "claude-opus-4-5-20251101", "claude-sonnet-4-5-20250929",
})

#: NVIDIA NIM multimodal vision models (verified on build.nvidia.com / NIM model metadata).
NIM_VISION_MODELS = frozenset({
    "minimaxai/minimax-m3.1-flash",
    "moonshotai/kimi-k3.1-pro",
    "thinkingmachines/inkling-2-mini",
    "thinkingmachines/inkling-2-small",
    "stepfun-ai/step-5-preview",
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
})

#: DeepSeek V4 input modalities (cold-cache fallback; inline PDF documents are not accepted on DeepSeek).
DEEPSEEK_INPUTS: dict[str, frozenset[str]] = {
    "deepseek-flash": frozenset({"image"}),
    "deepseek-v4-pro": frozenset(),
}


@dataclass(frozen=True)
class MediaCapability:
    """What one lead model can take in. ``known=False`` means the provider exposes nothing for it."""

    provider: str
    model_id: str
    inputs: frozenset[str] = field(default_factory=frozenset)
    tool_result_images: bool = False
    source: str = ""
    known: bool = True

    @property
    def image(self) -> bool:
        return "image" in self.inputs


#: TTL for cached dynamic provider modality catalogues (stale entries serve immediately and refresh in background).
CATALOGUE_TTL_SECONDS = 3600.0
_catalogues: dict[str, tuple[float, dict[str, frozenset[str]]]] = {}
_lock = threading.Lock()
_logged: set[tuple[str, str]] = set()
_warm_inflight: set[str] = set()


def set_media_capabilities(provider: str, catalogue: dict[str, frozenset[str]]) -> None:
    """Side-feed modality metadata into the TTL cache (e.g., from ``list_provider_models_async``)."""
    with _lock:
        _catalogues[provider] = (time.monotonic(), dict(catalogue))


def _fresh_catalogue(provider: str) -> dict[str, frozenset[str]] | None:
    with _lock:
        entry = _catalogues.get(provider)
    if entry is None:
        return None
    fetched_at, catalogue = entry
    return catalogue if (time.monotonic() - fetched_at) < CATALOGUE_TTL_SECONDS else None


def _client() -> httpx.Client:
    return httpx.Client(transport=HTTP_TRANSPORT)


def _api_key(provider: str) -> str | None:
    """The key for a provider whose model listing is read."""
    if provider == "anthropic":
        from agent.api.core.panel_agent import provider_api_key

        return provider_api_key("anthropic")
    return {"mistral": app_config.MISTRAL_API_KEY, "xai": app_config.XAI_API_KEY,
            "telnyx": app_config.TELNYX_API_KEY, "deepseek": app_config.DEEPSEEK_API_KEY}.get(provider)


def _mistral_catalogue(payload: Any) -> dict[str, frozenset[str]]:
    catalogue: dict[str, frozenset[str]] = {}
    for item in payload.get("data") or []:
        capabilities = item.get("capabilities") or {}
        inputs = frozenset(name for name, flag in (("image", capabilities.get("vision")), ("audio", capabilities.get("audio"))) if flag)
        for name in (item.get("id"), *(item.get("aliases") or [])):
            if name:
                catalogue[str(name)] = inputs
    return catalogue


def _xai_catalogue(payload: Any) -> dict[str, frozenset[str]]:
    catalogue: dict[str, frozenset[str]] = {}
    for item in payload.get("models") or []:
        inputs = frozenset(str(value).lower() for value in item.get("input_modalities") or []) & _ALL
        for name in (item.get("id"), *(item.get("aliases") or [])):
            if name:
                catalogue[str(name)] = inputs
    return catalogue


def _telnyx_catalogue(payload: Any) -> dict[str, frozenset[str]]:
    return {str(item["id"]): frozenset({"image"}) if item.get("is_vision_supported") else frozenset()
            for item in payload.get("data") or [] if item.get("id")}


def _deepseek_catalogue(payload: Any) -> dict[str, frozenset[str]]:
    catalogue: dict[str, frozenset[str]] = {}
    for item in payload.get("data") or []:
        model_id = item.get("id")
        if not model_id:
            continue
        modalities = item.get("input_modalities") or item.get("modalities")
        if isinstance(modalities, list):
            inputs = frozenset(str(value).lower() for value in modalities) & (_ALL - {"document"})
        elif isinstance(item.get("capabilities"), dict):
            caps = item["capabilities"]
            inputs = frozenset(name for name, flag in (("image", caps.get("vision")), ("audio", caps.get("audio"))) if flag)
        elif "is_vision_supported" in item or "vision" in item:
            inputs = frozenset({"image"}) if (item.get("is_vision_supported") or item.get("vision")) else frozenset()
        elif str(model_id) in DEEPSEEK_INPUTS:
            inputs = DEEPSEEK_INPUTS[str(model_id)]
        else:
            inputs = frozenset()
        catalogue[str(model_id)] = inputs
    return catalogue


_FETCHERS = {
    "mistral": (MISTRAL_MODELS_URL, _mistral_catalogue),
    "xai": (XAI_LANGUAGE_MODELS_URL, _xai_catalogue),
    "telnyx": (TELNYX_MODELS_URL, _telnyx_catalogue),
    "deepseek": (DEEPSEEK_MODELS_URL, _deepseek_catalogue),
}


def _catalogue(provider: str) -> dict[str, frozenset[str]] | None:
    """The provider's model -> inputs map from its own listing; ``None`` when it cannot be read now."""
    cached = _fresh_catalogue(provider)
    if cached is not None:
        return cached
    key = _api_key(provider)
    if not key:
        logger.warning("provider=<%s> | no API key: model input modalities cannot be read", provider)
        return None
    url, parse = _FETCHERS[provider]
    try:
        with _client() as client:
            response = client.get(url, headers={"Authorization": f"Bearer {key}"})
            response.raise_for_status()
            catalogue = parse(response.json())
    except Exception as error:  # a listing failure must never fail agent construction
        logger.warning("provider=<%s>, error=<%s> | model listing failed: input modalities unknown", provider, error)
        return None
    with _lock:
        _catalogues[provider] = (time.monotonic(), catalogue)
    return catalogue


def _unknown(provider: str, model_id: str, reason: str) -> MediaCapability:
    if (provider, model_id) not in _logged:
        _logged.add((provider, model_id))
        logger.warning("provider=<%s>, model=<%s> | media capability unknown (%s): treated as text-only",
                       provider, model_id, reason)
    return MediaCapability(provider, model_id, source=reason, known=False)


def _cached_entry_lookup(provider: str) -> tuple[dict[str, frozenset[str]] | None, bool]:
    with _lock:
        entry = _catalogues.get(provider)
    if entry is None:
        return None, False
    fetched_at, catalogue = entry
    return catalogue, (time.monotonic() - fetched_at) >= CATALOGUE_TTL_SECONDS


def _capability_from_cache(provider: str, model_id: str) -> MediaCapability:
    """Resolve capability from cached tables and static fallbacks without any blocking HTTP."""
    if provider in _FETCHERS:
        url = _FETCHERS[provider][0]
        catalogue, stale = _cached_entry_lookup(provider)
        if stale:
            _schedule_warm(provider)
        if catalogue is None:
            if provider == "deepseek" and model_id in DEEPSEEK_INPUTS:
                inputs = DEEPSEEK_INPUTS[model_id]
                return MediaCapability(
                    provider, model_id, inputs,
                    tool_result_images=("image" in inputs),
                    source=f"{url} (documented fallback)",
                )
            return _unknown(provider, model_id, f"{url} unavailable")
        if model_id not in catalogue:
            if provider == "deepseek" and model_id in DEEPSEEK_INPUTS:
                inputs = DEEPSEEK_INPUTS[model_id]
                return MediaCapability(
                    provider, model_id, inputs,
                    tool_result_images=("image" in inputs),
                    source=f"{url} (documented fallback)",
                )
            return _unknown(provider, model_id, f"not listed by {url}")
        inputs = catalogue[model_id]
        return MediaCapability(
            provider,
            model_id,
            inputs,
            tool_result_images=(provider in ("telnyx", "deepseek") and "image" in inputs),
            source=url,
        )
    if provider == "anthropic":
        catalogue, stale = _cached_entry_lookup("anthropic")
        if stale:
            _schedule_warm("anthropic")
        if catalogue is not None and model_id in catalogue:
            inputs = catalogue[model_id]
            return MediaCapability(
                provider, model_id, inputs, tool_result_images=("image" in inputs),
                source="https://api.anthropic.com/v1/models",
            )
        if model_id in ANTHROPIC_VISION_MODELS:
            return MediaCapability(provider, model_id, frozenset({"image"}), tool_result_images=True, source=ANTHROPIC_VISION_DOCS)
        return _unknown(provider, model_id, f"not in supportedModels of {ANTHROPIC_VISION_DOCS}")
    return media_capability(provider, model_id)


def media_capability(provider: str, model_id: str) -> MediaCapability:
    """The lead model's media inputs and whether tool-result images reach it (see the module docstring)."""
    if provider in _FETCHERS:
        url = _FETCHERS[provider][0]
        catalogue = _catalogue(provider)
        if catalogue is None:
            if provider == "deepseek" and model_id in DEEPSEEK_INPUTS:
                inputs = DEEPSEEK_INPUTS[model_id]
                return MediaCapability(
                    provider, model_id, inputs,
                    tool_result_images=("image" in inputs),
                    source=f"{url} (documented fallback)",
                )
            return _unknown(provider, model_id, f"{url} unavailable")
        if model_id not in catalogue:
            if provider == "deepseek" and model_id in DEEPSEEK_INPUTS:
                inputs = DEEPSEEK_INPUTS[model_id]
                return MediaCapability(
                    provider, model_id, inputs,
                    tool_result_images=("image" in inputs),
                    source=f"{url} (documented fallback)",
                )
            return _unknown(provider, model_id, f"not listed by {url}")
        inputs = catalogue[model_id]
        # Native Strands OpenAIResponsesModel (telnyx, deepseek) carries tool-result images; native MistralModel and
        # strands_xai.xAIModel carry images in user messages only (understand_media).
        return MediaCapability(
            provider,
            model_id,
            inputs,
            tool_result_images=(provider in ("telnyx", "deepseek") and "image" in inputs),
            source=url,
        )
    if provider == "gemini":
        if model_id not in GEMINI_INPUTS:
            return _unknown(provider, model_id, f"no model page under {GEMINI_MODEL_DOCS}")
        inputs = GEMINI_INPUTS[model_id]
        native = "image" in inputs and model_id.startswith(("gemini-3", "gemini-4"))
        return MediaCapability(provider, model_id, inputs, tool_result_images=native,
                               source=f"{GEMINI_MODEL_DOCS}{model_id}; {GEMINI_MULTIMODAL_FUNCTION_RESPONSES}")
    if provider == "anthropic":
        catalogue, _ = _cached_entry_lookup("anthropic")
        if catalogue is not None and model_id in catalogue:
            inputs = catalogue[model_id]
            return MediaCapability(
                provider, model_id, inputs, tool_result_images=("image" in inputs),
                source="https://api.anthropic.com/v1/models",
            )
        if model_id not in ANTHROPIC_VISION_MODELS:
            return _unknown(provider, model_id, f"not in supportedModels of {ANTHROPIC_VISION_DOCS}")
        return MediaCapability(provider, model_id, frozenset({"image"}), tool_result_images=True, source=ANTHROPIC_VISION_DOCS)
    if provider == "openai":
        return _unknown(provider, model_id, "the OpenAI models endpoint exposes no input modalities")
    if provider == "nim":
        if model_id in NIM_VISION_MODELS:
            return MediaCapability(
                provider,
                model_id,
                frozenset({"image"}),
                tool_result_images=False,
                source=f"NVIDIA NIM multimodal vision model ({model_id})",
            )
        return _unknown(provider, model_id, "the NIM models endpoint exposes no input modalities")
    return _unknown(provider, model_id, "unknown provider")


#: The SDK's MIME families for each input kind (``ModelCapabilities.accepted_mime_types`` takes ``type/*`` entries).
_MIME_FAMILIES: dict[str, tuple[str, ...]] = {
    "image": ("image/*",), "audio": ("audio/*",), "video": ("video/*",), "document": ("application/*", "text/*"),
}


def accepted_mime_types(provider: str, model_id: str) -> tuple[str, ...]:
    """``model_info.capabilities.accepted_mime_types`` from the inputs the provider lists for the model; ``()`` when unknown.

    With it set, Strands sends each media block the model can't read, in a message or a tool result, as a text saying
    it was omitted (``strands/models/_model_proxy.py``; docs: Model providers, "Model info").
    """
    capability = media_capability(provider, model_id)
    # One list covers messages and tool results, so pictures count only where they reach the model in a tool result.
    kinds = sorted(capability.inputs - (set() if capability.tool_result_images else {"image"}))
    return tuple(mime for kind in kinds for mime in _MIME_FAMILIES.get(kind, ()))


def _schedule_warm(provider: str) -> None:
    """Kick off a non-blocking single-flight warm-up on cache miss or staleness if an event loop is running."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    with _lock:
        entry = _catalogues.get(provider)
        fresh = entry is not None and (time.monotonic() - entry[0]) < CATALOGUE_TTL_SECONDS
        if fresh or provider in _warm_inflight:
            return
        _warm_inflight.add(provider)

    async def _run() -> None:
        try:
            await warm_media_capabilities(providers=(provider,), force=True)
        finally:
            with _lock:
                _warm_inflight.discard(provider)

    loop.create_task(_run())


def cached_accepted_mime_types(provider: str, model_id: str) -> tuple[str, ...] | None:
    """Non-blocking ``accepted_mime_types`` lookup for ``build_model()``.

    Returns immediately from static tables (``nim``, ``gemini``, ``openai``) or the already-warmed in-memory
    catalogue (refreshing stale entries in the background); returns ``None`` if a dynamic provider catalogue
    has not finished warming yet so ``build_model()`` never blocks on HTTP.
    """
    if provider not in _FETCHERS and provider != "anthropic":
        return accepted_mime_types(provider, model_id)
    if HTTP_TRANSPORT is not None and provider != "anthropic":
        return accepted_mime_types(provider, model_id)
    catalogue, stale = _cached_entry_lookup(provider)
    if stale:
        _schedule_warm(provider)
    if catalogue is None:
        _schedule_warm(provider)
        if provider == "anthropic":
            return accepted_mime_types(provider, model_id)
        if provider == "deepseek" and model_id in DEEPSEEK_INPUTS:
            inputs = DEEPSEEK_INPUTS[model_id]
            return tuple(mime for kind in sorted(inputs) for mime in _MIME_FAMILIES.get(kind, ()))
        return None
    if provider == "anthropic":
        inputs = catalogue.get(model_id)
        if inputs is None:
            return accepted_mime_types(provider, model_id)
        return tuple(mime for kind in sorted(inputs) for mime in _MIME_FAMILIES.get(kind, ()))
    inputs = catalogue.get(model_id, DEEPSEEK_INPUTS.get(model_id, frozenset()) if provider == "deepseek" else frozenset())
    kinds = sorted(inputs - (set() if provider in ("telnyx", "deepseek") else {"image"}))
    return tuple(mime for kind in kinds for mime in _MIME_FAMILIES.get(kind, ()))


async def warm_media_capabilities(*, providers: tuple[str, ...] | None = None, force: bool = False) -> None:
    """Asynchronously populate dynamic provider modality catalogues using the shared HTTP pool."""
    from agent.api.core.provider_clients import shared_http_client

    wanted = set(providers) if providers is not None else {*set(_FETCHERS), "anthropic"}
    client = shared_http_client()

    async def _fetch_one(provider: str, url: str, parse: Any) -> None:
        if not force and _fresh_catalogue(provider) is not None:
            return
        key = _api_key(provider)
        if not key:
            return
        try:
            response = await client.get(url, headers={"Authorization": f"Bearer {key}"})
            response.raise_for_status()
            catalogue = parse(response.json())
            with _lock:
                _catalogues[provider] = (time.monotonic(), catalogue)
        except Exception as error:
            logger.debug("provider=<%s>, error=<%s> | startup media-capability warm-up skipped", provider, error)

    async def _fetch_anthropic() -> None:
        if not force and _fresh_catalogue("anthropic") is not None:
            return
        key = _api_key("anthropic")
        if not key:
            return
        try:
            from anthropic import AsyncAnthropic

            catalogue: dict[str, frozenset[str]] = {}
            async with AsyncAnthropic(api_key=key) as anthropic_client:
                async for card in anthropic_client.models.list(limit=100):
                    model_id = getattr(card, "id", None)
                    caps = getattr(card, "capabilities", None)
                    if not isinstance(model_id, str) or caps is None:
                        continue
                    inputs: set[str] = set()
                    img_cap = getattr(caps, "image_input", None)
                    pdf_cap = getattr(caps, "pdf_input", None)
                    if img_cap is not None and getattr(img_cap, "supported", False):
                        inputs.add("image")
                    if pdf_cap is not None and getattr(pdf_cap, "supported", False):
                        inputs.add("document")
                    catalogue[model_id] = frozenset(inputs)
            with _lock:
                _catalogues["anthropic"] = (time.monotonic(), catalogue)
        except Exception as error:
            logger.debug("provider=<anthropic>, error=<%s> | startup media-capability warm-up skipped", error)

    tasks = [_fetch_one(p, url, parse) for p, (url, parse) in _FETCHERS.items() if p in wanted]
    if "anthropic" in wanted:
        tasks.append(_fetch_anthropic())
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)


def cached_tool_result_images(provider: str, model_id: str) -> bool | None:
    """Non-blocking read for model adapters: ``None`` until the provider's listing has been fetched."""
    if provider in _FETCHERS:
        if provider not in ("telnyx", "deepseek"):
            return False
        catalogue, stale = _cached_entry_lookup(provider)
        if stale:
            _schedule_warm(provider)
        if catalogue is None:
            if provider == "deepseek" and model_id in DEEPSEEK_INPUTS:
                return "image" in DEEPSEEK_INPUTS[model_id]
            return None
        return "image" in catalogue.get(model_id, DEEPSEEK_INPUTS.get(model_id, frozenset()) if provider == "deepseek" else frozenset())
    return media_capability(provider, model_id).tool_result_images


async def load_capability(provider: str, model_id: str) -> MediaCapability:
    """Resolve media capability asynchronously without sync ``httpx.Client`` calls on the event loop."""
    if HTTP_TRANSPORT is not None:
        return await asyncio.to_thread(media_capability, provider, model_id)
    if provider in _FETCHERS or provider == "anthropic":
        if _fresh_catalogue(provider) is None:
            await warm_media_capabilities(providers=(provider,))
        return _capability_from_cache(provider, model_id)
    return media_capability(provider, model_id)


def has_tool_result_images(messages: Any) -> bool:
    return any("image" in item for message in messages for block in message.get("content", [])
               if "toolResult" in block for item in block["toolResult"].get("content", []))


__all__ = ["ANTHROPIC_VISION_MODELS", "CATALOGUE_TTL_SECONDS", "DEEPSEEK_INPUTS", "accepted_mime_types", "GEMINI_INPUTS", "NIM_VISION_MODELS", "MediaCapability", "cached_tool_result_images",
           "has_tool_result_images", "load_capability", "media_capability", "set_media_capabilities", "warm_media_capabilities"]
