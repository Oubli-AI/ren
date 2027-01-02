"""The ElevenLabs agents in the model picker: the models as ElevenLabs lists them and xAI's beside them, each person's pick on
their own version of the agent, and the link a conversation opens with. Offline: the real SDK client over a transport that
answers as ElevenLabs' API does and keeps what it was asked, and a stand-in for xAI's two lists."""

import asyncio
import json
from collections import defaultdict
from typing import Any

import httpx
import pytest
from elevenlabs import AsyncElevenLabs
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.api.endpoints import elevenlabs_agents

TEXT, VOICE = elevenlabs_agents.AGENTS["text"], elevenlabs_agents.AGENTS["voice"]
OWNERS: dict[str, Any] = {"llm": "gpt-6.2-sol", "reasoning_effort": "max", "service_tier": "standard", "cascade_timeout_seconds": 15.0,
                          "backup_llm_config": {"preference": "override", "order": ["gemini-4-neon", "gemini-4-hydrogen"]}}
MINE: dict[str, Any] = {"llm": "claude-haiku-4-5", "reasoning_effort": None, "service_tier": "standard", "cascade_timeout_seconds": 6.0,
                        "backup_llm_config": {"preference": "default"}, "realtime_model": None}
#: What every save carries besides the pick: no model at another address, and the owner's tools at the same time.
KEPT: dict[str, Any] = {"custom_llm": None, "enable_parallel_tool_calls": True}
GROK: dict[str, Any] = {**MINE, "llm": "grok-4.7", "reasoning_effort": "xhigh"}


def _model(llm: str, retired: bool | None = None) -> dict[str, Any]:
    return {"llm": llm, "is_checkpoint": False, "max_tokens_limit": 1, "max_context_limit": 272_000, "supports_image_input": True,
            "supports_document_input": True, "supports_parallel_tool_calls": True, "available_reasoning_efforts": ["none", "low", "max"],
            "available_service_tiers": ["standard", "fast"],
            "deprecation_info": None if retired is None else {"llm": llm, "is_deprecated": retired}}


class _ElevenLabs:
    """ElevenLabs' API for two agents: `versions` holds each one's settings by branch, the owner's under None."""

    def __init__(self) -> None:
        self.asked: list[tuple[str, str, Any]] = []
        self.versions: dict[str, dict[str | None, dict[str, Any]]] = {
            TEXT: {None: {**OWNERS, **KEPT}},
            VOICE: {None: {**OWNERS, **KEPT, "reasoning_effort": None, "realtime_model": "eleven_realtime_v1_max"}}}
        self.branches: dict[str, list[dict[str, Any]]] = {TEXT: [], VOICE: []}
        self.refuse: dict[str, httpx.Response] = {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path, query = request.url.path.removeprefix("/v1/convai"), dict(request.url.params)
        body: dict[str, Any] = json.loads(request.content) if request.content else {}
        self.asked.append((request.method, path, {**query, **body}))
        if refusal := self.refuse.get(path):
            return refusal
        if path == "/llm/list":
            return httpx.Response(200, json={"llms": [_model("gpt-4o", True), _model("gpt-5.1", False), _model("gpt-6.2-sol"), _model("custom-llm")]})
        if path == "/conversation/get-signed-url":
            return httpx.Response(200, json={"signed_url": f"wss://{query.get('branch_id', 'owner')}"})
        if path == "/conversation/token":
            return httpx.Response(200, json={"token": f"token-{query.get('branch_id', 'owner')}"})
        _, _, agent, *rest = path.split("/")
        match request.method, rest:
            case "GET", []:
                prompt = dict(self.versions[agent][query.get("branch_id")])
                config = {"realtime_model": prompt.pop("realtime_model", None), "agent": {"prompt": {"prompt": "You are Oubli.", **prompt}}}
                return httpx.Response(200, json={"agent_id": agent, "name": agent, "metadata": {"created_at_unix_secs": 1, "updated_at_unix_secs": 1},
                                                 "version_id": "v-owner", "conversation_config": config})
            case "PATCH", []:
                config = body["conversation_config"]
                self.versions[agent][query["branch_id"]] = {**config["agent"]["prompt"], "realtime_model": config["realtime_model"]}
                return httpx.Response(200, json={})
            case "GET", ["branches"]:
                first = (int(query["page"]) - 1) * 100
                return httpx.Response(200, json={"results": self.branches[agent][first:first + 100]})
            case "POST", ["branches"]:
                branch = self.branch(agent, body["name"])
                return httpx.Response(200, json={"created_branch_id": branch["id"], "created_version_id": "v-1"})
            case "PATCH", ["branches", _]:
                return httpx.Response(200, json={})
            case "POST", ["branches", branch_id, "rebase"]:
                next(branch for branch in self.branches[agent] if branch["id"] == branch_id)["sync_status"]["last_attempt"]["outcome"] = "succeeded"
                return httpx.Response(200)
            case _:
                raise AssertionError(f"not asked of ElevenLabs: {request.method} {path}")

    def branch(self, agent: str, name: str, outcome: str = "succeeded") -> dict[str, Any]:
        branch = {"id": f"branch-{len(self.branches[agent])}", "name": name, "agent_id": agent, "description": "", "created_at": 1,
                  "last_committed_at": 1, "is_archived": False,
                  "sync_status": {"branch_id": "main", "last_attempt": {"outcome": outcome, "attempted_at": 1}}}
        self.branches[agent].append(branch)
        return branch

    def changes(self) -> list[tuple[str, str]]:
        return [(method, path) for method, path, _ in self.asked if method != "GET"]


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> _ElevenLabs:
    api = _ElevenLabs()
    client = AsyncElevenLabs(api_key="key", httpx_client=httpx.AsyncClient(transport=httpx.MockTransport(api)))
    monkeypatch.setattr(elevenlabs_agents, "elevenlabs", lambda: client)
    monkeypatch.setattr(elevenlabs_agents, "_updating", defaultdict(asyncio.Lock))
    windows = {"grok-4.7": 500_000, "grok-4.20-multi-agent-0309": 1_000_000, "grok-4.20-0309-reasoning": 1_000_000}

    def listed(provider: str) -> list[dict[str, str]]:
        return [{"id": llm, "provider": provider} for llm in (*windows, "grok-unpublished")]

    def window(provider: str, llm: str) -> int | None:
        return windows.get(llm) if provider == "xai" else None

    monkeypatch.setattr(elevenlabs_agents, "list_provider_models", listed)
    monkeypatch.setattr(elevenlabs_agents, "provider_context_window", window)
    return api


@pytest.fixture
def app(api: _ElevenLabs) -> TestClient:
    app = FastAPI()
    app.include_router(elevenlabs_agents.router)
    return TestClient(app)


def test_the_picker_gets_elevenlabs_own_list_and_the_owners_settings(app: TestClient, api: _ElevenLabs) -> None:
    text = app.get("/elevenlabs/text", params={"user_id": "u1"}).json()
    # Without what ElevenLabs switched off, and with xAI's in the place of its slot for a model at another address.
    assert [model["llm"] for model in text["models"]] == ["gpt-5.1", "gpt-6.2-sol", "grok-4.7", "grok-4.20-0309-reasoning"]
    assert text["models"][0] == _model("gpt-5.1", False)
    assert text["realtime"] == []
    assert text["default"] == text["mine"] == {**OWNERS, "realtime_model": None}
    voice = app.get("/elevenlabs/voice", params={"user_id": "u1"}).json()
    assert voice["realtime"] == ["eleven_realtime_v1_max", "eleven_realtime_v1_mini"]
    assert voice["mine"]["realtime_model"] == "eleven_realtime_v1_max"
    assert api.changes() == []


def test_a_pick_is_kept_on_the_persons_own_version_which_follows_the_owners(app: TestClient, api: _ElevenLabs) -> None:
    assert app.put("/elevenlabs/text", json={"user_id": "u1", "settings": MINE}).status_code == 204
    version = f"/agents/{TEXT}/branches/branch-0"
    assert [(method, path, body) for method, path, body in api.asked if method != "GET"] == [
        ("POST", f"/agents/{TEXT}/branches", {"parent_version_id": "v-owner", "name": "Oubli u1", "description": "Picked in Oubli's model picker."}),
        ("PATCH", version, {"auto_rebase": True}),
        # A model without reasoning levels has its level cleared, and only what the person picks is sent.
        ("PATCH", f"/agents/{TEXT}", {"branch_id": "branch-0", "conversation_config": {
            "realtime_model": None, "agent": {"prompt": {**{name: value for name, value in MINE.items() if name != "realtime_model"}, **KEPT}}}}),
    ]
    picked = app.get("/elevenlabs/text", params={"user_id": "u1"}).json()
    assert (picked["mine"], picked["default"]) == (MINE, {**OWNERS, "realtime_model": None})
    # The next pick changes the same version, and nobody else's.
    api.asked.clear()
    assert app.put("/elevenlabs/text", json={"user_id": "u1", "settings": {**MINE, "llm": "qwen3-4b"}}).status_code == 204
    assert api.changes() == [("PATCH", f"/agents/{TEXT}")]
    assert app.get("/elevenlabs/text", params={"user_id": "u1"}).json()["mine"]["llm"] == "qwen3-4b"
    assert app.get("/elevenlabs/text", params={"user_id": "u2"}).json()["mine"]["llm"] == "gpt-6.2-sol"


def test_grok_runs_through_elevenlabs_setting_for_a_model_at_another_address(app: TestClient, api: _ElevenLabs) -> None:
    grok, older = app.get("/elevenlabs/text", params={"user_id": "u1"}).json()["models"][2:]
    # As ElevenLabs describes any such model, with xAI's own context window and levels, and who bills it.
    assert grok == {**_model("custom-llm"), "llm": "grok-4.7", "max_context_limit": 500_000, "billed_by": "xAI",
                    "available_reasoning_efforts": ["low", "medium", "high", "xhigh"]}
    assert older["available_reasoning_efforts"] == []
    assert app.put("/elevenlabs/text", json={"user_id": "u1", "settings": GROK}).status_code == 204
    saved = api.versions[TEXT]["branch-0"]
    assert saved["llm"] == "custom-llm"
    assert saved["custom_llm"] == {"url": "https://api.x.ai/v1", "model_id": "grok-4.7", "api_type": "responses",
                                   "api_key": {"secret_id": "PSA0TvW8StsFz4IB62fo"}}
    assert app.get("/elevenlabs/text", params={"user_id": "u1"}).json()["mine"] == GROK
    # ElevenLabs turns tools at the same time off with it. The next pick turns them on again, and leaves xAI's address.
    saved["enable_parallel_tool_calls"] = False
    assert app.put("/elevenlabs/text", json={"user_id": "u1", "settings": MINE}).status_code == 204
    assert api.versions[TEXT]["branch-0"] == {**MINE, **KEPT}


def test_a_live_voice_after_grok_stands_on_the_owners_model(app: TestClient, api: _ElevenLabs) -> None:
    assert app.put("/elevenlabs/voice", json={"user_id": "u1", "settings": {**GROK, "realtime_model": "eleven_realtime_v1_mini"}}).status_code == 204
    assert api.versions[VOICE]["branch-0"] == {
        **GROK, **KEPT, "llm": "gpt-6.2-sol", "reasoning_effort": None, "realtime_model": "eleven_realtime_v1_mini"}


def test_xais_outage_hides_none_of_elevenlabs_models(app: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def down(provider: str) -> list[dict[str, str]]:
        raise RuntimeError("xAI is down")

    monkeypatch.setattr(elevenlabs_agents, "list_provider_models", down)
    assert [model["llm"] for model in app.get("/elevenlabs/text", params={"user_id": "u1"}).json()["models"]] == ["gpt-5.1", "gpt-6.2-sol"]


def test_a_conversation_opens_on_the_persons_version(app: TestClient, api: _ElevenLabs) -> None:
    # Past the first hundred versions.
    for number in range(150):
        _ = api.branch(TEXT, f"Oubli p{number}")
    _ = api.branch(VOICE, "Oubli p149")
    assert app.get("/elevenlabs/text/session", params={"user_id": "p149"}).json() == {"signedUrl": "wss://branch-149"}
    assert app.get("/elevenlabs/voice/session", params={"user_id": "p149"}).json() == {"conversationToken": "token-branch-0"}
    assert app.get("/elevenlabs/text/session", params={"user_id": "nobody"}).json() == {"signedUrl": "wss://owner"}
    assert api.changes() == []


@pytest.mark.parametrize("outcome", ["conflict", "rejected", "error"])
def test_a_pick_outlives_the_owners_change_of_the_same_setting(api: _ElevenLabs, outcome: str) -> None:
    version = api.branch(TEXT, "Oubli u1", outcome)["id"]
    api.versions[TEXT][version] = dict(MINE)

    async def two_at_once() -> tuple[str | None, str | None]:
        return await asyncio.gather(elevenlabs_agents._version("text", "u1"), elevenlabs_agents._version("text", "u1"))

    assert set(asyncio.run(two_at_once())) == {version}
    # Once: the owner's settings, the rest of the owner's changes, and the person's pick again.
    assert api.changes() == [("PATCH", f"/agents/{TEXT}"), ("POST", f"/agents/{TEXT}/branches/{version}/rebase"), ("PATCH", f"/agents/{TEXT}")]
    saved = [body["conversation_config"]["agent"]["prompt"]["llm"] for method, _, body in api.asked if method == "PATCH"]
    assert saved == ["gpt-6.2-sol", "claude-haiku-4-5"]
    assert api.versions[TEXT][version] == {**MINE, **KEPT}


def test_a_refusal_keeps_the_pick_and_reaches_the_person_in_elevenlabs_words(app: TestClient, api: _ElevenLabs) -> None:
    version = api.branch(TEXT, "Oubli u1", "conflict")["id"]
    api.versions[TEXT][version] = dict(MINE)
    api.refuse[f"/agents/{TEXT}/branches/{version}/rebase"] = httpx.Response(409, json={"detail": {"code": "conflict", "message": "The branch moved."}})
    refused = app.get("/elevenlabs/text/session", params={"user_id": "u1"})
    assert (refused.status_code, refused.json()) == (502, {"detail": "ElevenLabs: The branch moved."})
    assert api.versions[TEXT][version] == {**MINE, **KEPT}
    api.refuse["/llm/list"] = httpx.Response(503, text="upstream is down")
    assert app.get("/elevenlabs/voice", params={"user_id": "u1"}).json() == {"detail": "ElevenLabs: 503 upstream is down"}


def test_without_the_agents_key_the_picker_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ELEVENLABS_AGENTS_API_KEY", raising=False)
    app = FastAPI()
    app.include_router(elevenlabs_agents.router)
    refused = TestClient(app).get("/elevenlabs/text", params={"user_id": "u1"})
    assert (refused.status_code, refused.json()) == (
        503, {"detail": "ElevenLabs isn't set up on the server: ELEVENLABS_AGENTS_API_KEY is missing."})
