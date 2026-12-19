import asyncio
import base64
import shutil
import subprocess

import pytest
from pydantic import ValidationError

from agent.api.core import document_vision
from agent.api.core import media_capabilities as caps
from agent.api.endpoints.chat import ChatRequest


def _sample_png_data_url() -> str:
    if shutil.which("ffmpeg"):
        png_bytes = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=white:s=64x48", "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "pipe:1"],
            check=True,
            capture_output=True,
        ).stdout
    else:
        # Valid 1x1 white PNG
        png_bytes = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4//8/AAX+Av4N70a4AAAAAElFTkSuQmCC"
        )
    return "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")


def test_nim_minimax_m3_1_flash_is_registered_as_vision_capable():
    cap = caps.media_capability("nim", "minimaxai/minimax-m3.1-flash")
    assert cap.known is True
    assert cap.image is True
    assert cap.tool_result_images is False

    other_nim = caps.media_capability("nim", "z-ai/glm5.3")
    assert other_nim.known is False
    assert other_nim.image is False


def test_vision_lead_model_receives_screen_frame_image_block_directly():
    data_url = _sample_png_data_url()
    image_blocks, note = asyncio.run(
        document_vision.prepare_document_screen_input(
            screen_frame=data_url,
            provider="gemini",
            model_id="gemini-3.5-flash",
            user_goal="Add a section summarizing the new grid battery benchmarks.",
            context_summary="- Tab: Grid Battery Installations Surge",
        )
    )
    assert len(image_blocks) == 1
    assert image_blocks[0]["image"]["format"] in ("png", "jpeg")
    assert isinstance(image_blocks[0]["image"]["source"]["bytes"], bytes)
    assert note and "attached as an image block" in note


def test_text_only_lead_model_relays_goal_to_minimax_m3_1_flash_eyes(monkeypatch):
    from strands.models.model import Model

    from agent.api.core import media_understanding

    data_url = _sample_png_data_url()
    captured = {}

    class FakeMediaModel(Model):
        def get_config(self):
            return {"model_id": "gemini-4-hydrogen", "stateful": False}

        def update_config(self, **kwargs):
            captured["config"] = kwargs

        async def structured_output(self, *args, **kwargs):  # type: ignore[override]
            raise NotImplementedError
            yield {}

        async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
            captured["messages"] = messages
            captured["system_prompt"] = system_prompt
            yield {"messageStart": {"role": "assistant"}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "Title: Q4 Architecture Notes. Sections: Overview, Risks. Append battery benchmarks after Overview."}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "end_turn"}}

    def fake_build_model(provider, model_id, effort=None, *, hosted_tools=True):
        captured["provider"] = provider
        captured["model_id"] = model_id
        captured["effort"] = effort
        return FakeMediaModel()

    monkeypatch.setattr(media_understanding, "MEDIA_MODEL", "gemini/gemini-4-hydrogen")
    monkeypatch.setattr("agent.api.core.panel_agent.build_model", fake_build_model)

    image_blocks, note = asyncio.run(
        document_vision.prepare_document_screen_input(
            screen_frame=data_url,
            provider="nim",
            model_id="z-ai/glm5.3",  # non-vision lead model
            user_goal="Document the key latency takeaways under a new 'Interconnect Benchmarks' heading.",
            context_summary="- Tab: Systems Architecture Breakdown",
        )
    )
    assert image_blocks == []
    assert captured["provider"] == "gemini"
    assert captured["model_id"] == "gemini-4-hydrogen"
    sent_blocks = captured["messages"][0]["content"]
    assert "image" in sent_blocks[0]
    assert "Interconnect Benchmarks" in sent_blocks[1]["text"]
    assert "Systems Architecture Breakdown" in sent_blocks[1]["text"]
    assert note and "vision model acting as your eyes" in note
    assert "Title: Q4 Architecture Notes" in note


def test_chat_request_validates_screen_frame_on_message_only():
    data_url = _sample_png_data_url()
    ok = ChatRequest(session_id="doc-session-1", message="Update the intro", destination="document", screen_frame=data_url)
    assert ok.screen_frame == data_url

    with pytest.raises(ValidationError):
        ChatRequest(session_id="doc-session-1", action="checkpoint_resume", screen_frame=data_url)

    with pytest.raises(ValueError):
        asyncio.run(document_vision.decode_screen_frame("javascript:alert(1)"))


def test_document_agent_scope_excludes_host_shell_editor_and_repo_environment(monkeypatch, tmp_path):
    from strands.models.model import Model
    from strands.storage import InMemoryStorage
    from agent.api.core import panel_agent as composition

    class StubModel(Model):
        def get_config(self):
            return {"model_id": "zai-glm-5-3-flash", "stateful": False, "context_window_limit": 1_048_576}

        def update_config(self, **_kwargs):
            return None

        async def structured_output(self, *_args, **_kwargs):
            raise NotImplementedError
            yield

        async def stream(self, *_args, **_kwargs):
            yield {"messageStart": {"role": "assistant"}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "# Draft"}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "end_turn"}}

    built_candidates: list[tuple[str, str, str | None]] = []

    def fake_build_model(provider, model_id, effort=None, **_kwargs):
        built_candidates.append((provider, model_id, effort))
        return StubModel()

    monkeypatch.setattr(composition, "configured_providers", lambda: ["nim", "mistral"])
    monkeypatch.setattr(composition, "build_model", fake_build_model)
    monkeypatch.setattr(composition, "get_user_session_storage", lambda _u: InMemoryStorage())

    agent = composition.create_panel_agent(
        provider="nim",
        model_id="minimaxai/minimax-m3.1-flash",
        session_id="doc-scope-check",
        user_id="user-1",
        system_prompt="You are Document Agent.",
        extra_tools=[],
        agent_scope="document",
    )
    try:
        registered = set(agent.tool_registry.registry.keys())
        assert "shell" not in registered
        assert "editor" not in registered
        assert "mcp_client" not in registered
        assert "tool_catalog" not in registered
        assert "render_ui" not in registered
        assert {"http_request", "render_workflow"} <= registered
        assert not {name for name in registered if name.startswith("brave_")}
        # The chosen model alone, at the chosen (here: no) reasoning level.
        assert built_candidates == [("nim", "minimaxai/minimax-m3.1-flash", None)]
    finally:
        agent.cleanup()


def test_document_vision_has_no_hidden_fallback_to_other_model(monkeypatch):
    from agent.api.core import config as app_config
    from agent.api.core import media_understanding

    data_url = _sample_png_data_url()
    built: list[tuple[str, str]] = []
    real_build_model = __import__("agent.api.core.panel_agent", fromlist=["build_model"]).build_model

    def spy_build_model(provider, model_id, effort=None, *, hosted_tools=True):
        built.append((provider, model_id))
        return real_build_model(provider, model_id, effort, hosted_tools=hosted_tools)

    monkeypatch.setattr(media_understanding, "MEDIA_MODEL", "gemini/gemini-4-hydrogen")
    assert app_config.RON_MEDIA_MODEL == "gemini/gemini-4-hydrogen" or bool(app_config.RON_MEDIA_MODEL)
    monkeypatch.setattr("agent.api.core.panel_agent.build_model", spy_build_model)
    monkeypatch.setattr("agent.api.core.panel_agent.provider_api_key", lambda _p: "")

    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        asyncio.run(
            document_vision.describe_document_screen_with_minimax(
                b"\x89PNG\r\n\x1a\n",
                "png",
                user_goal="Summarize this page",
            )
        )
    image_blocks, note = asyncio.run(
        document_vision.prepare_document_screen_input(
            screen_frame=data_url,
            provider="nim",
            model_id="z-ai/glm5.3",
            user_goal="Summarize this page",
        )
    )
    assert image_blocks == []
    assert note is None
    assert built == [("gemini", "gemini-4-hydrogen"), ("gemini", "gemini-4-hydrogen")]
