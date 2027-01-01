"""Vibe's studio on ren: every kind's models from each provider's own list, the direct call that makes each thing with the
picked one, and the library that keeps it. Offline: the providers' clients are doubles that record what they were asked."""

import asyncio
import base64
import inspect
import json
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from google.genai.types import File, FileState
from xai_sdk.aio import image as xai_image
from xai_sdk.aio import video as xai_video
from xai_sdk.proto import image_pb2

from agent.api.core import config, studio, studio_models
from agent.api.endpoints import vibe


def test_the_library_keeps_lists_serves_and_forgets_what_vibe_made(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    item = studio.keep("user-1", "speech", "gemini", "hello", "Hello", b"RIFF", "audio/wav")
    app = FastAPI()
    app.include_router(vibe.router)
    client = TestClient(app)
    assert [found["id"] for found in client.get("/vibe/library", params={"user_id": "user-1"}).json()] == [item.id]
    assert client.get(f"/vibe/library/{item.id}", params={"user_id": "user-1"}).content == b"RIFF"
    assert client.delete(f"/vibe/library/{item.id}", params={"user_id": "user-1"}).status_code == 200
    assert client.get("/vibe/library", params={"user_id": "user-1"}).json() == []


class _Media:
    def __init__(self, kind: str, data: str = "", uri: str = "", mime: str = "") -> None:
        self.type, self.data, self.uri, self.mime_type = kind, data, uri, mime


class _Step:
    def __init__(self, *content: _Media) -> None:
        self.type, self.content = "model_output", list(content)


class _Google:
    """Google's client as studio uses it: one interactions.create per make, and its Files API for clips."""

    def __init__(self, *outputs: _Media) -> None:
        self.calls: list[dict] = []
        self.outputs = outputs
        #: What the Files API says of a file each time it is asked, then ACTIVE.
        self.states: list[FileState] = []
        self.files_asked: list[str] = []
        self.aio = self
        self.interactions = self
        self.files = self

    async def create(self, **asked):
        from google.genai.interactions import Interaction

        self.calls.append(asked)
        interaction = Interaction.model_construct(id=f"v1_{len(self.calls)}", status="completed", steps=[_Step(*self.outputs)], output_text="la la")
        return interaction

    async def upload(self, *, file: Path, config: dict[str, str]) -> File:
        self.files_asked.append(f"upload {file.read_bytes().decode()} {config['mime_type']}")
        return File(name="files/up", uri="https://google.test/v1beta/files/up")

    async def get(self, *, name: str) -> File:
        self.files_asked.append(f"get {name}")
        return File(name=name, state=self.states.pop(0) if self.states else FileState.ACTIVE)

    async def download(self, *, file: str) -> bytes:
        assert not self.states, "downloaded before it was ready"
        return f"downloaded {file}".encode()


def test_google_makes_every_picture_and_a_change_continues_its_interaction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio
    import base64

    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    google = _Google(_Media("image", base64.b64encode(b"layer1").decode(), mime="image/png"),
                     _Media("image", base64.b64encode(b"layer2").decode(), mime="image/png"))
    monkeypatch.setattr(studio, "gemini", lambda: google)
    first = asyncio.run(studio.make("user-1", "image", "gemini", "a koi pond, in layers", options={"aspect_ratio": "4:5"}))
    assert [item.model for item in first] == ["gemini-nano-banana-3"] * 2
    assert [studio.audio("user-1", item.id)[0].read_bytes() for item in first] == [b"layer1", b"layer2"]
    assert google.calls[0]["response_format"] == {"type": "image", "aspect_ratio": "4:5"}
    assert "previous_interaction_id" not in google.calls[0]
    changed = asyncio.run(studio.make("user-1", "image", "gemini", "make the water gold", source=first[0].id))
    # The model keeps working on its own result: the change continues its interaction and sends no copy of it.
    assert google.calls[1]["previous_interaction_id"] == "v1_1"
    assert google.calls[1]["input"] == [{"type": "text", "text": "make the water gold"}]
    assert changed[0].source == first[0].id


@pytest.fixture
def waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The waits between two looks at a clip, which take no time here."""
    waited: list[float] = []

    async def sleep(seconds: float) -> None:
        waited.append(seconds)

    monkeypatch.setattr(studio, "asyncio", SimpleNamespace(sleep=sleep))
    return waited


def test_a_picture_made_elsewhere_goes_to_google_as_input_and_a_clip_comes_down_by_uri(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, waits: list[float]) -> None:
    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    google = _Google(_Media("video", uri="files/abc", mime="video/mp4"))
    google.states = [FileState.PROCESSING, FileState.PROCESSING]
    monkeypatch.setattr(studio, "gemini", lambda: google)
    photo = studio.upload("user-1", "dog.png", b"PNG", "image/png")
    assert photo.kind == "image"
    clip = asyncio.run(studio.make("user-1", "video", "gemini", "the dog runs", source=photo.id, options={"duration": "8s"}))[0]
    assert google.calls[0]["model"] == "gemini-omni-1.2-flash"
    assert google.calls[0]["input"][0] == {"type": "image", "data": "UE5H", "mime_type": "image/png"}
    assert google.calls[0]["response_format"] == {"type": "video", "delivery": "uri", "duration": "8s"}
    assert studio.audio("user-1", clip.id)[0].read_bytes() == b"downloaded files/abc"
    # It is only brought down once Google says it is ready, asked every 5 seconds as Google's page does.
    assert google.files_asked == ["get files/abc"] * 3 and waits == [5, 5]


def test_a_clip_goes_to_google_through_its_files_once_it_is_ready(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, waits: list[float]) -> None:
    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    google = _Google(_Media("image", base64.b64encode(b"poster").decode()))
    google.states = [FileState.PROCESSING]
    monkeypatch.setattr(studio, "gemini", lambda: google)
    clip = studio.upload("user-1", "run.mp4", b"MP4", "video/mp4")
    poster = asyncio.run(studio.make("user-1", "image", "gemini", "a poster of this", references=[clip.id]))[0]
    assert google.files_asked == ["upload MP4 video/mp4", "get files/up", "get files/up"] and waits == [5]
    assert google.calls[0]["input"][0] == {"type": "video", "uri": "https://google.test/v1beta/files/up", "mime_type": "video/mp4"}
    # An answer that names no type is the one Google's page gives.
    assert poster.mime == "image/jpeg"
    google.states = [FileState.FAILED]
    with pytest.raises(RuntimeError, match="couldn't get the clip ready"):
        asyncio.run(studio.make("user-1", "image", "gemini", "a poster of this", references=[clip.id]))
    assert len(google.calls) == 1


def test_google_making_nothing_says_what_google_said(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    monkeypatch.setattr(studio, "gemini", lambda: _Google())
    with pytest.raises(RuntimeError, match=r"^gemini-nano-banana-3 made nothing \(completed\)\. la la$"):
        asyncio.run(studio.make("user-1", "image", "gemini", "a dog"))


def test_a_lyria_song_keeps_its_lyrics_and_asks_for_no_format(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio
    import base64

    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    google = _Google(_Media("audio", base64.b64encode(b"ID3").decode(), mime="audio/mpeg"))
    monkeypatch.setattr(studio, "gemini", lambda: google)
    song = asyncio.run(studio.make("user-1", "song", "gemini", "a night-drive synth song", model="lyria-4"))[0]
    assert "response_format" not in google.calls[0] and google.calls[0]["model"] == "lyria-4"
    assert song.text == "la la" and song.mime == "audio/mpeg"


def test_the_agents_vibe_tool_copies_what_it_made_into_the_game(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import asyncio
    import base64
    import json

    monkeypatch.setattr(studio, "LIBRARY", tmp_path / "library")
    monkeypatch.setattr(studio, "gemini", lambda: _Google(_Media("image", base64.b64encode(b"sprite").decode(), mime="image/png")))
    project = tmp_path / "game"
    tools = studio.VibeTools("user-1", project)
    said = asyncio.run(tools.vibe_create(kind="image", prompt="a pixel dog sprite"))
    made = json.loads(said.removeprefix("Made and kept in Vibe: "))
    assert Path(made[0]["project_file"]).read_bytes() == b"sprite"
    assert Path(made[0]["project_file"]).parent == project / "assets"


def _http(monkeypatch: pytest.MonkeyPatch, answer: Callable[[httpx.Request], httpx.Response]) -> None:
    """Every plain HTTP call the studio makes gets [answer]."""
    def client() -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(answer))

    monkeypatch.setattr(studio, "shared_http_client", client)
    monkeypatch.setattr(studio_models, "shared_http_client", client)


class _Lists:
    """The model lists of Google and ElevenLabs, as their SDKs hand them over."""

    def __init__(self, google: list[tuple[str, str]] | Exception, elevenlabs: list[tuple[str, bool]]) -> None:
        self.google, self.speaking = google, elevenlabs

    def gemini(self) -> SimpleNamespace:
        async def pager() -> AsyncIterator[SimpleNamespace]:
            assert not isinstance(self.google, Exception)
            for name, display_name in self.google:
                yield SimpleNamespace(name=name, display_name=display_name)

        async def listed() -> AsyncIterator[SimpleNamespace]:
            if isinstance(self.google, Exception):
                raise self.google
            return pager()

        return SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(list=listed)))

    def elevenlabs(self) -> SimpleNamespace:
        async def listed() -> list[SimpleNamespace]:
            return [SimpleNamespace(model_id=model, name=model.upper(), can_do_text_to_speech=speaks) for model, speaks in self.speaking]

        return SimpleNamespace(models=SimpleNamespace(list=listed))


GOOGLE = [("models/gemini-3.8-flash", "Gemini 3.8 Flash"), ("models/gemini-2.5-flash-preview-tts", "Gemini 2.5 Flash TTS"),
          ("models/gemini-3.1-flash-image", "Nano Banana 2"), ("models/gemini-nano-banana-3", "Nano Banana 3"),
          ("models/nano-banana-pro-preview", "Nano Banana Pro"), ("models/gemini-omni-1.2-flash", "Gemini Omni 1.2 Flash"),
          ("models/lyria-4", "Lyria 4"), ("models/lyria-3.5", "Lyria 3.5"), ("models/lyria-realtime-exp", "Lyria RealTime"),
          ("models/gemini-3.1-flash-tts-preview", "Gemini 3.1 Flash TTS"), ("models/gemini-3.8-flash-tts", "Gemini 3.8 Flash TTS"),
          ("models/genie-4", "Genie 4"), ("models/gemini-live-duplex-1", "Gemini Live 1 Duplex")]


def _grok_lists(request: httpx.Request) -> httpx.Response:
    """xAI's two lists, the only ones asked for by plain HTTP."""
    assert (request.method, request.url.host, request.headers["Authorization"]) == ("GET", "api.grok.com", "Bearer grok-key")
    ids = {"/v1/image-generation-models": ["grok-imagine-image-2.0"],
           "/v1/video-generation-models": ["grok-imagine-video-1.5", "grok-imagine-video"]}[request.url.path]
    return httpx.Response(200, json={"models": [{"id": model} for model in ids]})


def _keys(monkeypatch: pytest.MonkeyPatch, lists: _Lists) -> None:
    monkeypatch.setattr(studio_models, "gemini", lists.gemini)
    monkeypatch.setattr(studio_models, "elevenlabs", lists.elevenlabs)
    monkeypatch.setattr(config, "GEMINI_API_KEY", "google-key")
    monkeypatch.setattr(config, "NVIDIA_NIM_API_KEY", "nvidia-key")
    monkeypatch.setattr(config, "XAI_API_KEY", "grok-key")
    monkeypatch.setenv("ELEVENLABS_TOOLS_API_KEY", "elevenlabs-key")


def _models() -> dict[str, Any]:
    app = FastAPI()
    app.include_router(vibe.router)
    return TestClient(app).get("/vibe/models").json()


def test_every_kind_offers_the_models_its_providers_list(monkeypatch: pytest.MonkeyPatch) -> None:
    _keys(monkeypatch, _Lists(GOOGLE, [("eleven_v4", True), ("eleven_v3", True), ("eleven_flash_v2_5", True), ("scribe_v3", False)]))
    _http(monkeypatch, _grok_lists)
    found = _models()
    ids = {kind: [(model["provider"], model["id"]) for model in found[kind]["models"]] for kind in
           ("world", "image", "video", "song", "sound", "speech", "voice", "dialogue", "play")}
    google = {kind: [model for provider, model in models if provider == "gemini"] for kind, models in ids.items()}
    # Google's default first, then its own order; no model that can't make the kind.
    assert google == {"world": ["genie-4"], "image": ["gemini-nano-banana-3", "gemini-3.1-flash-image"], "video": ["gemini-omni-1.2-flash"],
                      "song": ["lyria-4", "lyria-3.5"], "sound": [], "speech": ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview"],
                      "voice": ["gemini-3.8-flash-tts"], "dialogue": [], "play": ["gemini-live-duplex-1"]}
    assert found["image"]["models"][0] == {"provider": "gemini", "id": "gemini-nano-banana-3", "name": "Nano Banana 3"}
    assert {provider for provider, _ in ids["world"] + ids["play"]} == {"gemini"}
    assert [model for provider, model in ids["speech"] if provider == "elevenlabs"] == ["eleven_v4", "eleven_v3", "eleven_flash_v2_5"]
    assert ids["dialogue"] == [("elevenlabs", "eleven_v4"), ("elevenlabs", "eleven_v3")]
    assert ids["sound"] == [("elevenlabs", "eleven_text_to_sound_v3"), ("elevenlabs", "eleven_text_to_sound_v2")]
    assert ("elevenlabs", "music_v2_5") in ids["song"] and ("elevenlabs", "eleven_ttv_v3") in ids["voice"]
    assert ("elevenlabs", "veo-3.1-generate-001") in ids["video"] and ("elevenlabs", "gpt-image-2") in ids["image"]
    # The ones NVIDIA's pages name; Grok's in xAI's order.
    assert [pair for pair in ids["image"] if pair[0] == "nim"] == [
        ("nim", "black-forest-labs/flux-3-image-klein"), ("nim", "black-forest-labs/flux.2-klein-4b")]
    assert [pair for pair in ids["image"] + ids["video"] if pair[0] == "xai"] == [
        ("xai", "grok-imagine-image-2.0"), ("xai", "grok-imagine-video-1.5"), ("xai", "grok-imagine-video")]
    # As the apps installed before the picker read them.
    assert found["gemini"] == {kind: google[kind] for kind in ("image", "video", "song")}
    assert "veo-3.1-generate-001" in found["elevenlabs"]["video"]


def test_a_provider_that_doesnt_answer_says_so_and_hides_no_other(monkeypatch: pytest.MonkeyPatch) -> None:
    _keys(monkeypatch, _Lists(RuntimeError("quota"), [("eleven_v3", True)]))
    monkeypatch.setattr(config, "NVIDIA_NIM_API_KEY", None)
    _http(monkeypatch, lambda request: httpx.Response(503))
    found = _models()
    assert found["image"]["errors"] == {"gemini": "Model list failed: quota", "xai": found["image"]["errors"]["xai"]}
    assert "503" in found["image"]["errors"]["xai"]
    assert {model["provider"] for model in found["image"]["models"]} == {"elevenlabs"}
    assert found["sound"]["errors"] == {} and found["speech"]["models"][0]["id"] == "eleven_v3"


class _ElevenLabs:
    """ElevenLabs' client as studio uses it: what each call was asked, and a made file for it."""

    def __init__(self) -> None:
        self.asked: dict[str, dict[str, Any]] = {}
        self.flows = SimpleNamespace(image=SimpleNamespace(create_and_wait=self._flow), video=SimpleNamespace(create_and_wait=self._flow))
        self.text_to_speech = SimpleNamespace(convert=self._sound("speech"))
        self.text_to_dialogue = SimpleNamespace(convert=self._sound("dialogue"))
        self.text_to_sound_effects = SimpleNamespace(convert=self._sound("sound"))
        self.music = SimpleNamespace(compose=self._sound("song"), video_to_music=self._sound("score"))
        self.text_to_voice = SimpleNamespace(design=self._design, create=self._save)

    async def _flow(self, *, request: Any) -> SimpleNamespace:
        self.asked["flow"] = request.model_dump(by_alias=True, exclude_none=True)
        return SimpleNamespace(status="completed", content_url="https://files.test/made", content_mime_type="video/mp4", error_message=None)

    def _sound(self, name: str) -> Callable[..., AsyncIterator[bytes]]:
        async def made(**asked: Any) -> AsyncIterator[bytes]:
            self.asked[name] = asked
            yield b"ID3"

        return made

    async def _design(self, **asked: Any) -> SimpleNamespace:
        self.asked["voice"] = asked
        return SimpleNamespace(previews=[SimpleNamespace(generated_voice_id="g1", audio_base_64="SUQz", media_type="audio/mpeg")])

    async def _save(self, **asked: Any) -> SimpleNamespace:
        return SimpleNamespace(voice_id="v1")


@pytest.fixture
def elevenlabs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> _ElevenLabs:
    client = _ElevenLabs()
    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    monkeypatch.setattr(studio, "elevenlabs", lambda: client)
    _http(monkeypatch, lambda request: httpx.Response(200, content=b"made"))
    return client


def test_the_picked_elevenlabs_model_makes_the_thing(elevenlabs: _ElevenLabs) -> None:
    clip = studio.upload("user-1", "clip.mp4", b"MP4", "video/mp4")
    lines = {"lines": [{"voice": "v1", "text": "Hi"}]}
    makes: list[tuple[str, studio.Kind, str, dict[str, Any]]] = [
        ("speech", "speech", "eleven_v4", {"voice": "v1"}), ("dialogue", "dialogue", "eleven_v4", {"options": lines}),
        ("sound", "sound", "eleven_text_to_sound_v2", {}), ("song", "song", "music_v2", {}),
        ("score", "song", "music_v2", {"source": clip.id}), ("voice", "voice", "eleven_ttv_v4", {}),
    ]
    for call, kind, model, asked in makes:
        made = asyncio.run(studio.make("user-1", kind, "elevenlabs", "a storm", model=model, **asked))[0]
        assert elevenlabs.asked[call]["model_id"] == model
        assert (made.provider, made.model) == ("elevenlabs", model)
    # With none picked, the ones ElevenLabs asks callers to name; the agents say gemini by default, and these are still ElevenLabs'.
    asyncio.run(studio.make("user-1", "song", "elevenlabs", "a storm"))
    assert elevenlabs.asked["song"]["model_id"] == "music_v2_5"
    assert asyncio.run(studio.make("user-1", "sound", "gemini", "a storm"))[0].provider == "elevenlabs"
    assert elevenlabs.asked["sound"]["model_id"] == "eleven_text_to_sound_v3"


def test_an_elevenlabs_clip_model_gets_what_it_takes(elevenlabs: _ElevenLabs) -> None:
    photo = studio.upload("user-1", "dog.png", b"PNG", "image/png")
    bark = studio.upload("user-1", "bark.mp3", b"ID3", "audio/mpeg")
    picture = {"type": "inline_base64", "content_base64": "UE5H", "mime_type": "image/png"}
    recording = {"type": "inline_base64", "content_base64": "SUQz", "mime_type": "audio/mpeg"}

    def asked(model: str, *references: str) -> dict[str, Any]:
        made = asyncio.run(studio.make("user-1", "video", "elevenlabs", "the dog runs", model=model, references=references))[0]
        assert studio.audio("user-1", made.id)[0].read_bytes() == b"made"
        return elevenlabs.asked["flow"]

    assert asked("bytedance-seedance-v2.5", photo.id, bark.id) == {
        "model_id": "bytedance-seedance-v2.5", "prompt": "the dog runs", "images": [picture], "audios": [recording]}
    assert asked("veo-3.1-generate-001", photo.id) == {
        "model_id": "veo-3.1-generate-001", "prompt": "the dog runs", "images": [{"image": picture, "role": "subject"}]}
    assert asked("veo-3.1-generate-001") == {"model_id": "veo-3.1-generate-001", "prompt": "the dog runs"}
    # Aurora takes a picture and what it says, and no words.
    assert asked("creatify-aurora-2", photo.id, bark.id) == {"model_id": "creatify-aurora-2", "image": picture, "audio": recording}
    with pytest.raises(ValueError, match="a picture and a recording"):
        asked("creatify-aurora-2", photo.id)
    with pytest.raises(ValueError, match="bark.mp3 can't be given"):
        asked("veo-3.1-generate-001", bark.id)
    with pytest.raises(ValueError, match="Pick a model"):
        asked("")


class _Grok:
    """xAI's client as studio uses it; each call must fit the SDK's own signature."""

    def __init__(self, api_key: str | None) -> None:
        self.image = self.video = self

    async def __aenter__(self) -> "_Grok":
        return self

    async def __aexit__(self, *_: object) -> None: ...

    asked: dict[str, Any] = {}
    allowed = True

    async def sample(self, *args: Any, **asked: Any) -> xai_image.ImageResponse:
        _Grok.asked = inspect.signature(xai_image.Client.sample).bind(self, *args, **asked).arguments
        encoded = "data:image/jpeg;base64," + base64.b64encode(b"JPG").decode() if _Grok.allowed else ""
        picture = image_pb2.GeneratedImage(base64=encoded, respect_moderation=_Grok.allowed)
        return xai_image.ImageResponse(image_pb2.ImageResponse(images=[picture]), 0)

    async def generate(self, *args: Any, **asked: Any) -> SimpleNamespace:
        _Grok.asked = inspect.signature(xai_video.Client.generate).bind(self, *args, **asked).arguments
        return SimpleNamespace(url="https://vidgen.test/made.mp4")


def test_grok_makes_pictures_and_clips_from_words_pictures_and_a_clip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    monkeypatch.setattr("xai_sdk.AsyncClient", _Grok)
    _http(monkeypatch, lambda request: httpx.Response(200, content=str(request.url).encode()))
    dog, hat = (studio.upload("user-1", f"{name}.png", name.encode(), "image/png") for name in ("dog", "hat"))
    clip = studio.upload("user-1", "run.mp4", b"MP4", "video/mp4")
    dog_url, hat_url = (f"data:image/png;base64,{base64.b64encode(name).decode()}" for name in (b"dog", b"hat"))

    def asked(kind: studio.Kind, source: str = "", *references: str) -> dict[str, Any]:
        made = asyncio.run(studio.make("user-1", kind, "xai", "a dog", model="grok", source=source, references=references))[0]
        path, item = studio.audio("user-1", made.id)
        assert (item.provider, item.model, item.source) == ("xai", "grok", source or None)
        assert (path.read_bytes(), item.mime) == ((b"JPG", "image/jpeg") if kind == "image" else (b"https://vidgen.test/made.mp4", "video/mp4"))
        return {name: value for name, value in _Grok.asked.items() if name.endswith(("url", "urls"))}

    assert asked("image") == {} and _Grok.asked["prompt"] == "a dog" and _Grok.asked["model"] == "grok"
    assert asked("image", dog.id) == {"image_url": dog_url}
    assert asked("image", dog.id, hat.id) == {"image_urls": [dog_url, hat_url]}
    assert asked("video", "", dog.id) == {"image_url": dog_url}
    assert asked("video", "", dog.id, hat.id) == {"reference_image_urls": [dog_url, hat_url]}
    assert asked("video", clip.id) == {"video_url": "data:video/mp4;base64,TVA0"}
    with pytest.raises(ValueError, match="run.mp4 can't be given"):
        asked("image", clip.id)
    monkeypatch.setattr(_Grok, "allowed", False)
    with pytest.raises(RuntimeError, match="filter stopped"):
        asked("image")
    with pytest.raises(ValueError, match="doesn't make that"):
        asked("song")


def test_nvidia_makes_a_picture_from_words_and_keeps_nothing_it_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    monkeypatch.setattr(config, "NVIDIA_NIM_API_KEY", "nvidia-key")
    reason = "SUCCESS"

    def answer(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://ai.api.nvidia.com/v1/genai/labs/klein"
        assert request.headers["Authorization"] == "Bearer nvidia-key" and json.loads(request.content) == {"prompt": "a dog"}
        return httpx.Response(200, json={"artifacts": [{"base64": base64.b64encode(b"JPG").decode(), "finishReason": reason, "seed": 1}]})

    _http(monkeypatch, answer)
    made = asyncio.run(studio.make("user-1", "image", "nim", "a dog", model="labs/klein"))[0]
    assert studio.audio("user-1", made.id)[0].read_bytes() == b"JPG" and made.mime == "image/jpeg"
    reason = "CONTENT_FILTERED"
    with pytest.raises(RuntimeError, match="made nothing: CONTENT_FILTERED"):
        asyncio.run(studio.make("user-1", "image", "nim", "a dog", model="labs/klein"))
    with pytest.raises(ValueError, match="only words"):
        asyncio.run(studio.make("user-1", "image", "nim", "a dog", model="labs/klein", references=[made.id]))
    _http(monkeypatch, lambda request: httpx.Response(410, text="end of life"))
    with pytest.raises(RuntimeError, match="NVIDIA answered 410: end of life"):
        asyncio.run(studio.make("user-1", "image", "nim", "a dog", model="labs/klein"))
    assert studio.library("user-1") == [made]


def test_the_picked_google_model_speaks_designs_and_builds_the_world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from google.genai.interactions import Interaction

    monkeypatch.setattr(studio, "LIBRARY", tmp_path)
    asked: list[str] = []

    class Google(SimpleNamespace):
        async def create(self, *, model: str = "", voice: dict[str, Any] | None = None, **_: Any) -> Any:
            asked.append(voice["model"] if voice else model)
            sample = _Media("audio", base64.b64encode(b"RIFF").decode(), mime="audio/wav")
            if voice:
                return SimpleNamespace(id="voice-1", display_name="Storm", sample_audio=sample)
            return Interaction.model_construct(id="i1", output_audio=sample)

    async def token(interaction: str) -> SimpleNamespace:
        return SimpleNamespace(auth_token=f"token for {interaction}")

    google = Google()
    google.aio = SimpleNamespace(voices=google, interactions=google)
    google.auth_tokens = SimpleNamespace(create=token)
    monkeypatch.setattr(studio, "gemini", lambda: google)
    lite = "gemini-3.8-flash-lite-tts"
    assert asyncio.run(studio.make("user-1", "speech", "gemini", "hi", voice="Kore", model=lite))[0].model == lite
    assert asyncio.run(studio.make("user-1", "voice", "gemini", "a storm", model=lite))[0].voice == "voice-1"
    assert asyncio.run(studio.world("user-1", "a beach", model="genie-5"))["authToken"] == "token for i1"
    asyncio.run(studio.world("user-1", "a beach"))
    assert asked == [lite, lite, "genie-5", "genie-4"]
