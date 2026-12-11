"""Tests for RonNIMModel (agent/api/core/nim_model.py) against NVIDIA NIM wire invariants."""

from __future__ import annotations

import asyncio
import copy
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import httpx
import pytest
from strands import Agent, tool
from strands.models.openai import OpenAIModel
from strands.vended_plugins.context_injector import ContextInjector, InjectionContext
from strands.vended_plugins.todos import Todos

from agent.api.core import config as app_config
from agent.api.core import panel_agent
from agent.api.core.nim_model import RonNIMModel

TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_nim_model_subclasses_sdk_openai_model_with_client_default_timeouts(monkeypatch):
    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-offline-test")

    model = panel_agent.build_model("nim", "minimaxai/minimax-m3.1-flash")
    assert type(model) is RonNIMModel
    assert isinstance(model, OpenAIModel)
    assert model._custom_client.api_key == "nvapi-offline-test"
    assert str(model._custom_client.base_url).rstrip("/") == app_config.NVIDIA_NIM_BASE_URL
    assert model._custom_client.max_retries == 0


def test_pictures_go_through_strands_model_info(monkeypatch):
    """A model NIM lists no inputs for takes none (Strands then sends each picture as a note, the loop test below)."""
    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-offline-test")
    model = panel_agent.build_model("nim", "minimaxai/minimax-m3.1-flash")
    assert model.model_info.capabilities.accepted_mime_types == ()


@pytest.mark.parametrize("tool_count", [1, 2])
@pytest.mark.parametrize("inline_context", [False, True])
@pytest.mark.parametrize("context", [None, "<system-reminder>Your current todo list: []</system-reminder>", "Steering"])
def test_tool_results_precede_injected_user_text(monkeypatch, tool_count, inline_context, context):
    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-offline-test")
    model = panel_agent.build_model("nim", "z-ai/glm-5.3-flash", "high")
    ids = [f"call0000{i}" for i in range(tool_count)]
    tool_result_blocks = [
        {"toolResult": {"toolUseId": call_id, "status": "success", "content": [{"text": "done"}]}}
        for call_id in ids
    ]
    if context and inline_context:
        trailing = [{"role": "user", "content": [*tool_result_blocks, {"text": context}]}]
    else:
        trailing = [
            {"role": "user", "content": tool_result_blocks},
            *([{"role": "user", "content": [{"text": context}]}] if context else []),
        ]
    messages = [
        {"role": "user", "content": [{"text": "Check the browser"}]},
        {
            "role": "assistant",
            "content": [
                {"reasoningContent": {"reasoningText": {"text": "Inspecting first"}}},
                *[{"toolUse": {"toolUseId": call_id, "name": "inspect", "input": {}}} for call_id in ids],
            ],
        },
        *trailing,
    ]
    original = copy.deepcopy(messages)
    request = model.format_request(messages, system_prompt="Be helpful")
    formatted = request["messages"]
    assert [m["role"] for m in formatted] == [
        "system",
        "user",
        "assistant",
        *(["tool"] * tool_count),
        *(["user"] if context else []),
    ]
    assert [m["tool_call_id"] for m in formatted if m["role"] == "tool"] == ids
    if context:
        assert formatted[-1]["content"] == [{"type": "text", "text": context}]
    assert messages == original


def test_empty_or_none_tool_specs_omit_tools_and_tool_choice(monkeypatch):
    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-offline-test")
    model = panel_agent.build_model("nim", "minimaxai/minimax-m3.1-flash")
    messages = [{"role": "user", "content": [{"text": "Summarize this conversation."}]}]

    req_none = model.format_request(messages, tool_specs=None)
    assert "tools" not in req_none
    assert "tool_choice" not in req_none

    req_empty = model.format_request(messages, tool_specs=[], tool_choice={"auto": {}})
    assert "tools" not in req_empty
    assert "tool_choice" not in req_empty

    spec = {
        "name": "ping",
        "description": "Ping",
        "inputSchema": {"json": {"type": "object", "properties": {}}},
    }
    req_with_tool = model.format_request(messages, tool_specs=[spec], tool_choice={"auto": {}})
    assert len(req_with_tool["tools"]) == 1
    assert req_with_tool["tool_choice"] == "auto"


def test_reasoning_only_assistant_turn_preserves_role_alternation(monkeypatch):
    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-offline-test")
    model = panel_agent.build_model("nim", "z-ai/glm-5.3-flash", "max")
    messages = [
        {"role": "user", "content": [{"text": "First prompt"}]},
        {"role": "assistant", "content": [{"reasoningContent": {"reasoningText": {"text": "Thinking interrupted..."}}}]},
        {"role": "user", "content": [{"text": "[recovery] Continue."}]},
    ]
    formatted = model.format_request(messages, system_prompt="System")["messages"]
    assert [m["role"] for m in formatted] == ["system", "user", "assistant", "user"]
    assert formatted[2] == {"role": "assistant", "content": ""}


class _StrictNIMHandler(BaseHTTPRequestHandler):
    """Strict OpenAI Chat Completions / NVIDIA NIM validator for end-to-end Strands Agent loop tests."""

    requests: list[dict[str, Any]] = []

    def _reject(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self) -> None:  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).requests.append(body)

        # Invariant 1: NIM rejects `"tools": []` with HTTP 400.
        if "tools" in body and body["tools"] == []:
            self._reject(
                400,
                {
                    "message": "Validation: tools array cannot be empty; omit the field entirely to disable tool use",
                    "type": "Bad Request",
                    "code": 400,
                },
            )
            return

        # Invariant 2: Non-vision NIM endpoints reject screenshot image_url payloads (422 safety screening).
        messages = body.get("messages") or []
        if "image_url" in json.dumps(messages):
            self._reject(422, {"error": {"message": "input rejected by content safety screening"}})
            return

        # Invariant 3: Every assistant message with tool_calls must be immediately followed by its tool results,
        # never interrupted by a role="user" message, and no two user messages may appear consecutively.
        expected_tool_ids: list[str] = []
        prev_role: str | None = None
        for msg in messages:
            role = msg["role"]
            if expected_tool_ids:
                if role != "tool" or msg.get("tool_call_id") not in expected_tool_ids:
                    self._reject(
                        400,
                        {"error": {"message": f"Expected tool result for {expected_tool_ids}, got role={role!r}"}},
                    )
                    return
                expected_tool_ids.remove(msg["tool_call_id"])
            elif role == "user" and prev_role == "user":
                self._reject(400, {"error": {"message": "Consecutive user messages are not allowed"}})
                return

            if role == "assistant" and msg.get("tool_calls"):
                expected_tool_ids = [tc["id"] for tc in msg["tool_calls"]]
            prev_role = role

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        chunk = {"id": "nim-1", "object": "chat.completion.chunk", "created": 0, "model": body["model"]}

        has_tool_result = any(m["role"] == "tool" for m in messages)
        if body.get("tools") and not has_tool_result:
            events = [
                {
                    **chunk,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"role": "assistant", "reasoning_content": "Let me take a screenshot first."},
                            "finish_reason": None,
                        }
                    ],
                },
                {
                    **chunk,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {
                                "tool_calls": [
                                    {
                                        "index": 0,
                                        "id": "call_nim_1",
                                        "type": "function",
                                        "function": {"name": "take_screenshot", "arguments": "{}"},
                                    }
                                ]
                            },
                            "finish_reason": None,
                        }
                    ],
                },
                {**chunk, "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}]},
            ]
        else:
            events = [
                {
                    **chunk,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"role": "assistant", "reasoning_content": "Read DOM snapshot.", "content": "Done."},
                            "finish_reason": None,
                        }
                    ],
                },
                {**chunk, "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]},
                {**chunk, "choices": [], "usage": {"prompt_tokens": 20, "completion_tokens": 5, "total_tokens": 25}},
            ]
        for event in events:
            self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        del format, args


def test_end_to_end_strands_agent_loop_against_strict_nim_server(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), _StrictNIMHandler)
    server.daemon_threads = True
    _StrictNIMHandler.requests = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-offline-test")
    monkeypatch.setattr(panel_agent, "NVIDIA_NIM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")

    @tool
    def take_screenshot() -> dict[str, Any]:
        """Return both DOM JSON and a PNG screenshot like Playwright MCP browser_take_screenshot."""
        return {
            "status": "success",
            "content": [
                {"json": {"title": "Flights", "price": "$199"}},
                {"image": {"format": "png", "source": {"bytes": TINY_PNG}}},
            ],
        }

    async def render_browser_context(_ctx: InjectionContext) -> str:
        return "Active tab: https://www.google.com/travel/flights"

    injector = ContextInjector(render_browser_context, trigger="everyTurn", name="ron:request-context")

    try:
        lead = Agent(
            model=panel_agent.build_model("nim", "minimaxai/minimax-m3.1-flash"),
            system_prompt="You are a browser assistant.",
            tools=[take_screenshot],
            plugins=[Todos(), injector],
            callback_handler=None,
        )
        result = asyncio.run(lead.invoke_async("Check flights."))
        assert str(result).strip() == "Done."
        assert len(_StrictNIMHandler.requests) == 2
        second_roles = [m["role"] for m in _StrictNIMHandler.requests[1]["messages"]]
        assert second_roles == ["system", "user", "assistant", "tool", "user"]

        # Tool-less side call (e.g. SummarizingConversationManager / MemoryExtractor / GoalLoop judge).
        side = Agent(
            model=panel_agent.build_model("nim", "minimaxai/minimax-m3.1-flash"),
            system_prompt="Summarize.",
            callback_handler=None,
        )
        side_result = asyncio.run(side.invoke_async("Summarize this turn."))
        assert str(side_result).strip() == "Done."
        assert "tools" not in _StrictNIMHandler.requests[2]
    finally:
        server.shutdown()
        server.server_close()


class _StalledOrErroredNIMHandler(BaseHTTPRequestHandler):
    """Simulates NVIDIA NVCF stalled sockets (0 bytes) and empty-body 504s with nvcf-* headers."""

    calls: list[str] = []
    release = threading.Event()

    def do_POST(self) -> None:  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        model = body["model"]
        type(self).calls.append(model)
        if model == "deepseek-ai/deepseek-v4.1-flash":
            type(self).release.wait(timeout=5.0)
            return
        if model == "minimaxai/minimax-m3.1-flash":
            # Starts the reply, then goes silent mid-stream.
            chunk = {"id": "c1", "object": "chat.completion.chunk", "model": model,
                     "choices": [{"index": 0, "delta": {"role": "assistant", "content": "Framing"}, "finish_reason": None}]}
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.flush()
            type(self).release.wait(timeout=5.0)
            return
        self.send_response(504)
        self.send_header("Content-Length", "0")
        self.send_header("nvcf-status", "errored")
        self.send_header("nvcf-error-source", "upstream_status")
        self.send_header("nvcf-reqid", "req-nvcf-504")
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        del format, args


def test_504_nim_endpoint_gets_fresh_agents_on_the_same_model(monkeypatch, tmp_path):
    from strands import ModelRetryStrategy
    from strands.storage import InMemoryStorage

    from agent.api.core.panel_runtime import PanelRuntimeManager

    server = ThreadingHTTPServer(("127.0.0.1", 0), _StalledOrErroredNIMHandler)
    server.daemon_threads = True
    _StalledOrErroredNIMHandler.calls = []
    _StalledOrErroredNIMHandler.release.clear()
    threading.Thread(target=server.serve_forever, daemon=True).start()

    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-offline-test")
    monkeypatch.setattr(panel_agent, "NVIDIA_NIM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setenv("PANEL_STORAGE", "file")
    monkeypatch.setattr(app_config, "SESSION_STORAGE_DIR", tmp_path / "sessions")

    assert panel_agent.build_model("nim", "deepseek-ai/deepseek-v4.1-flash").get_config()["context_window_limit"] == 1_048_576

    constructed: list[tuple[Agent, Any]] = []

    async def factory(*, user_id, session_id, selection, options, runtime_options):
        agent = await asyncio.to_thread(
            panel_agent.create_panel_agent,
            provider=selection["provider"],
            model_id=selection["model_id"],
            reasoning_effort=selection.get("reasoning_effort"),
            browser="user",
            session_id=session_id,
            user_id=user_id,
            system_prompt="Be concise.",
            extra_tools=[],
            options=options,
            runtime_options=runtime_options,
        )
        constructed.append((agent, getattr(agent, "_retry_strategy", None)))
        return agent

    async def scenario() -> None:
        stores: dict[str, InMemoryStorage] = {}
        manager = PanelRuntimeManager(
            factory=factory,
            storage_factory=lambda user: stores.setdefault(user, InMemoryStorage()),
        )
        try:
            # Empty-body NVCF 504: every failure gets a fresh agent on the same model until the run is stopped.
            session_504 = await manager.start(
                "u1",
                "s-504",
                "Hello",
                selection={"provider": "nim", "model_id": "z-ai/glm-5.3-flash", "browser": "user"},
            )
            while len(_StalledOrErroredNIMHandler.calls) < 3:
                await asyncio.sleep(0.05)
            await manager.cancel("u1", "s-504")
            await session_504.wait()
            assert session_504.status == "cancelled"
            assert set(_StalledOrErroredNIMHandler.calls) == {"z-ai/glm-5.3-flash"}
            assert len(constructed) >= 3
        finally:
            await manager.shutdown()

    try:
        asyncio.run(scenario())
    finally:
        _StalledOrErroredNIMHandler.release.set()
        server.shutdown()
        server.server_close()


def test_nim_catalogue_includes_requested_models_with_windows_vision_and_efforts(monkeypatch):
    from agent.api.core import context_windows, media_capabilities as caps

    monkeypatch.setattr(app_config, "NVIDIA_NIM_API_KEY", "nvapi-offline-test")

    expected = {
        "moonshotai/kimi-k3.1-pro": (1_048_576, ("low", "high", "max")),
        "thinkingmachines/inkling-2-mini": (1_000_000, ("none", "minimal", "low", "medium", "high", "xhigh", "max")),
        "thinkingmachines/inkling-2-small": (1_000_000, ("none", "minimal", "low", "medium", "high", "xhigh", "max")),
        "stepfun-ai/step-5-preview": (1_000_000, ()),
        "nvidia/nemotron-3.5-super-vl-120b-a12b": (1_048_576, ("none", "low", "high")),
    }

    listed = panel_agent.list_provider_models("nim")
    ids = [entry["id"] for entry in listed]
    assert len(ids) == len(set(ids))
    by_id = {entry["id"]: entry for entry in listed}

    for model_id, (window, efforts) in expected.items():
        assert model_id in by_id
        assert by_id[model_id]["provider"] == "nim"
        assert by_id[model_id]["owned_by"] == model_id.split("/", 1)[0]
        assert panel_agent.infer_provider(model_id) == "nim"
        assert context_windows.provider_context_window("nim", model_id) == window
        assert panel_agent.NIM_REASONING_EFFORTS_BY_MODEL.get(model_id, ()) == efforts

        cap = caps.media_capability("nim", model_id)
        assert cap.known is True
        assert cap.image is True
        assert cap.tool_result_images is False
        assert model_id in cap.source

        model = panel_agent.build_model("nim", model_id, efforts[-1] if efforts else None)
        assert type(model) is RonNIMModel
        assert model.context_window_limit == window
        assert model.model_info.capabilities.accepted_mime_types == ()

        with pytest.raises(ValueError, match="does not accept reasoning_effort"):
            panel_agent.build_model("nim", model_id, "unsupported-effort")

    # Telnyx mixed-case Kimi K3.1 Pro still infers Telnyx when provider is omitted.
    assert panel_agent.infer_provider("moonshotai/Kimi-K3.1-Pro") == "telnyx"
