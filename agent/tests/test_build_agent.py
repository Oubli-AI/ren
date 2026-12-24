"""Oubli's Build Agent (core/build_agent.py): its create_harness composition on the chosen model alone.

The model tests drive the real ``openai`` client and the harness agent against a local HTTP server that speaks the
OpenAI chat-completions stream.
"""

from __future__ import annotations

import asyncio
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from strands.agent.conversation_manager import SummarizingConversationManager
from strands.models.openai import OpenAIModel
from strands.storage import InMemoryStorage
from strands.vended_plugins.context_offloader import ContextOffloader

from agent.api.core import build_agent
from agent.api.core import config as app_config
from agent.api.core import panel_agent, panel_storage

GLM_NIM = "z-ai/glm-5.3-flash"


@pytest.fixture
def providers(monkeypatch):
    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nim-test-key")
    monkeypatch.setattr(app_config, "MISTRAL_API_KEY", "mistral-test-key")
    monkeypatch.setenv("RON_CHAT_PROVIDERS", "nim,mistral")
    monkeypatch.setattr(panel_storage, "_storage", InMemoryStorage())


def test_build_destination_is_a_harness_agent_in_its_workspace(providers):
    from strands_harness.plugins import EnvironmentContext

    from agent.api.core.build_workspace import workspace_root
    from agent.api.endpoints import chat

    agent = asyncio.run(chat._create_runtime_agent(
        user_id="default", session_id="build-session", options={}, runtime_options={},
        selection={"provider": "nim", "model_id": GLM_NIM, "destination": "build"}))
    root = workspace_root("default", "build-session")
    # The chosen model alone: no router, no reasoning level the user did not pick.
    assert agent._model_router is None
    assert isinstance(agent.model, OpenAIModel) and agent.model.config["model_id"] == GLM_NIM
    assert "params" not in agent.model.config
    tools = set(agent.tool_registry.registry)
    assert {"shell", "read", "write", "edit", "http_request", "todo_write"} <= tools
    assert not tools & {"tool_catalog", "mcp_client", "editor"}
    plugins = list(agent._plugin_registry._plugins.values())
    assert not any(isinstance(plugin, EnvironmentContext) for plugin in plugins)
    assert root.is_dir() and (root.stat().st_mode & 0o777) == 0o700
    assert "You are Oubli's Build Agent." in agent.system_prompt and str(root) in agent.system_prompt
    # The panel composition's context modes, so Build threads saved by it restore (see the restore test).
    manager = agent.conversation_manager
    assert type(manager) is SummarizingConversationManager and manager.preserve_recent_messages == 4
    assert manager.summarization_agent is None
    assert any(isinstance(plugin, ContextOffloader) for plugin in plugins)


@pytest.mark.parametrize("context", ["sliding", "agentic"])
def test_build_agent_context_modes_match_the_panel(providers, context):
    from strands.agent.conversation_manager import SlidingWindowConversationManager
    from strands.experimental.context_manager import ContextManager

    from agent.api.endpoints import chat

    agent = asyncio.run(chat._create_runtime_agent(
        user_id="default", session_id=f"build-{context}", options={"context": context}, runtime_options={},
        selection={"provider": "nim", "model_id": GLM_NIM, "destination": "build"}))
    plugins = list(agent._plugin_registry._plugins.values())
    if context == "sliding":
        assert type(agent.conversation_manager) is SlidingWindowConversationManager
        assert any(isinstance(plugin, ContextOffloader) for plugin in plugins)
    else:
        assert any(isinstance(plugin, ContextManager) for plugin in plugins)


class _ChatCompletions(BaseHTTPRequestHandler):
    """``POST /v1/chat/completions``: ``hang`` models never answer, every other model streams one reply."""

    requests: list[dict] = []
    hang: set[str] = set()
    release = threading.Event()

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).requests.append({"path": self.path, "model": body["model"], "at": time.monotonic(),
                                    "reasoning_effort": body.get("reasoning_effort"),
                                    "roles": [message["role"] for message in body["messages"]]})
        if body["model"] in self.hang:
            self.release.wait(30)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        chunk = {"id": "c1", "object": "chat.completion.chunk", "created": 0, "model": body["model"]}
        for event in (
            {**chunk, "choices": [{"index": 0, "delta": {"role": "assistant", "content": "Hello from GLM."},
                                   "finish_reason": None}]},
            {**chunk, "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]},
            {**chunk, "choices": [], "usage": {"prompt_tokens": 9, "completion_tokens": 4, "total_tokens": 13}},
        ):
            self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *_args) -> None:
        pass


@pytest.fixture
def nim_server(monkeypatch):
    """NVIDIA's chat-completions served locally: ``openai/gpt-oss-20b`` never answers, GLM 5.3 Flash does."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), _ChatCompletions)
    server.daemon_threads = True
    _ChatCompletions.requests, _ChatCompletions.hang = [], {"openai/gpt-oss-20b"}
    _ChatCompletions.release.clear()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(panel_agent, "NVIDIA_NIM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setenv("RON_CHAT_PROVIDERS", "nim")
    try:
        yield _ChatCompletions
    finally:
        _ChatCompletions.release.set()
        server.shutdown()
        server.server_close()


def _side_models(provider, model_id, effort):
    return lambda _name: build_agent.build_side_model(provider, model_id, effort)


def test_a_silent_model_fails_the_turn_with_its_own_error_and_no_other_model_is_called(providers, nim_server):
    agent = build_agent.create_build_agent(
        user_id="default", session_id="no-fallback", browser="user",
        model=panel_agent.build_model("nim", "openai/gpt-oss-20b", None),
        side_model_factory=_side_models("nim", "openai/gpt-oss-20b", None))
    with pytest.raises(Exception):
        asyncio.run(agent.invoke_async("Say hello."))
    assert {r["model"] for r in nim_server.requests} == {"openai/gpt-oss-20b"}


def test_a_build_thread_saved_by_the_panel_composition_restores_into_the_build_agent(providers, nim_server):
    """Build threads were saved by ``create_panel_agent`` (``SummarizingConversationManager``) before this module."""
    from strands import Agent

    from strands.session import SnapshotSessionManager

    from agent.api.core.panel_storage import get_user_session_storage, thread_agent_id

    def thread():
        return {"agent_id": thread_agent_id("default"),
                "session_manager": SnapshotSessionManager("old-build", storage=get_user_session_storage("default"))}

    saved = Agent(model=panel_agent.build_model("nim", GLM_NIM, "max"), callback_handler=None,
                  conversation_manager=SummarizingConversationManager(
                      summarization_agent=Agent(model=panel_agent.build_model("nim", GLM_NIM, None),
                                                callback_handler=None),
                      preserve_recent_messages=4),
                  **thread())
    asyncio.run(saved.invoke_async("The dev server port is 4100."))

    agent = build_agent.create_build_agent(
        user_id="default", session_id="old-build", browser="user", callback_handler=None,
        model=panel_agent.build_model("nim", GLM_NIM, None),
        side_model_factory=_side_models("nim", GLM_NIM, None), **thread())
    assert [message["role"] for message in agent.messages] == ["user", "assistant"]
    assert str(asyncio.run(agent.invoke_async("Which port?"))).strip() == "Hello from GLM."
    assert nim_server.requests[-1]["roles"] == ["system", "user", "assistant", "user"]


def test_vibe_destination_is_the_build_agent_with_vibes_studio_and_googles_skills(providers):
    from agent.api.core.build_workspace import workspace_root
    from agent.api.endpoints import chat

    agent = asyncio.run(chat._create_runtime_agent(
        user_id="default", session_id="vibe-session", options={}, runtime_options={},
        selection={"provider": "nim", "model_id": GLM_NIM, "destination": "vibe"}))
    tools = set(agent.tool_registry.registry)
    assert {"shell", "read", "write", "edit", "vibe_create", "vibe_voices", "vibe_library"} <= tools
    assert "In Vibe you build games" in agent.system_prompt and str(workspace_root("default", "vibe-session")) in agent.system_prompt
    assert agent.name == "Oubli Vibe Agent"
    assert {"genie-4-live-world", "gemini-omni-flash-api"} <= {path.name for path in build_agent.GEMINI_SKILLS.iterdir()}


def test_the_build_agent_has_no_vibe_tools_or_gemini_skills(providers):
    from agent.api.endpoints import chat

    agent = asyncio.run(chat._create_runtime_agent(
        user_id="default", session_id="build-session-2", options={}, runtime_options={},
        selection={"provider": "nim", "model_id": GLM_NIM, "destination": "build"}))
    assert not {"vibe_create", "vibe_voices", "vibe_library"} & set(agent.tool_registry.registry)
    assert "In Vibe" not in agent.system_prompt
    # The model chooses background per call; the research agent always runs there.
    assert agent._background_tasks._policy["research_agent"] == "always" and agent._background_tasks._policy["*"] == "agentic"


def test_vibes_round_table_is_kept_in_its_library_with_the_squad_run_that_holds_it(providers, monkeypatch, tmp_path):
    from agent.api.core import deep_research, studio
    from agent.api.endpoints import chat

    monkeypatch.setattr(app_config, "DEEPGRAM_API_KEY", "deepgram-test-key")
    monkeypatch.setattr(app_config, "livekit_configured", lambda: True)
    monkeypatch.setattr(app_config, "RON_DEEP_RESEARCH_ARTIFACTS_DIR", tmp_path / "runs")
    monkeypatch.setattr(studio, "LIBRARY", tmp_path / "vibe")
    agent = asyncio.run(chat._create_runtime_agent(
        user_id="default", session_id="vibe-made", options={}, runtime_options={},
        selection={"provider": "nim", "model_id": GLM_NIM, "destination": "vibe"}))
    assert {"record_podcast", "prepare_round_table", "use_skill"} <= set(agent.tool_registry.registry)
    hosts = [{"name": "Ana", "voice": "flux-sienna-en", "about": "Asks.", "character": "maya", "position": "Build it."},
             {"name": "Ben", "voice": "flux-cole-en", "about": "Explains.", "character": "kenji", "position": "Too costly."}]
    result = agent.tool.prepare_round_table(
        topic="Tidal power", moderator={"name": "Mo", "voice": "flux-heather-en", "about": "Keeps it fair.", "character": "eleanor"},
        experts=hosts, questions=["Is it worth it?"], evidence=[], record_direct_tool_call=False)
    assert result["status"] == "success" and "Vibe's Library" in result["content"][0]["text"]
    run = deep_research.kept_run_id("default", "vibe-made")
    [item] = studio.library("default")
    assert (item.kind, item.provider, item.title, item.run) == ("round_table", "livekit", "Tidal power", run)
    kept = asyncio.run(deep_research.load_run("default", run))
    assert kept is not None and "round_table" in kept.meta["outcomes"] and kept.meta["status"] == "completed"
