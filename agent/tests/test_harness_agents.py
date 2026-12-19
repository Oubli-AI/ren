"""Specialist agents: the harness portable config, stored via the supabase client, invoked in-process."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import pytest

from agent.api.core import harness_agents
from agent.api.core.harness_agents import SignInRequired, create_harness_tools, harness_table, owner_uuid

OWNER = str(uuid.uuid4())

ECHO_MODEL = '''
from strands.models import Model


class EchoModel(Model):
    def get_config(self):
        return {"model_id": "echo", "stateful": False}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        text = "".join(block.get("text", "") for block in messages[-1]["content"])
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": f"specialist saw: {text}"}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn"}}


model = EchoModel()
'''


class FakePostgrest:
    """The PostgREST requests the supabase client sends for harness_agents (trigger-maintained updated_at)."""

    def __init__(self) -> None:
        self.rows: dict[str, dict[str, Any]] = {}
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        params = dict(request.url.params)
        if request.method == "POST":
            assert params["on_conflict"] == "owner_id,name"
            body = json.loads(request.content)
            body = body[0] if isinstance(body, list) else body
            existing = next((row for row in self.rows.values()
                             if row["owner_id"] == body["owner_id"] and row["name"] == body["name"]), None)
            row = {**(existing or {"id": str(uuid.uuid4())}), **body, "updated_at": datetime.now(timezone.utc).isoformat()}
            self.rows[row["id"]] = row
            return httpx.Response(201, json=[row])
        rows = list(self.rows.values())
        for field in ("owner_id", "id"):
            if field in params:
                rows = [row for row in rows if row[field] == params[field].removeprefix("eq.")]
        return httpx.Response(200, json=rows)


@pytest.fixture
def postgrest(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "sb_secret_test")
    return FakePostgrest()


@pytest.fixture
def table(postgrest):
    return asyncio.run(harness_table(httpx.AsyncClient(transport=httpx.MockTransport(postgrest))))


@pytest.fixture
def echo_config(tmp_path: Path) -> dict[str, Any]:
    (tmp_path / "echo_model.py").write_text(ECHO_MODEL)
    return {"name": "Echo", "description": "Echoes tasks.", "instructions": "Echo the task.",
            "modelModule": {"module": str(tmp_path / "echo_model.py"), "export": "model"}, "builtinTools": []}


def test_guests_must_sign_in_and_the_service_key_is_required(monkeypatch):
    with pytest.raises(SignInRequired):
        owner_uuid("default")
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SUPABASE_SERVICE_ROLE_KEY"):
        asyncio.run(harness_table())


@pytest.mark.asyncio
async def test_create_harness_stores_the_portable_config_and_upserts_by_name(table, postgrest, echo_config):
    create, listing, _call_specialist = create_harness_tools(OWNER, table=table)
    config = {**echo_config, "tools": [{"module": "./research/exa.py", "export": "exa_search"}],
              "mcpServers": {"user_browser": {"command": "electron-playwright-mcp"}}}
    first = await create(config=config)
    assert "exa_search" in set(first["registered_tools"])
    assert "a2a_client" not in set(first["registered_tools"]), "no external RON_A2A_AGENTS configured"
    stored = postgrest.rows[first["id"]]["config"]
    assert stored["tools"] == [{"kind": "tool", "module": "./research/exa.py", "export": "exa_search"}]
    assert stored["mcpServers"] == {"user_browser": {"command": "electron-playwright-mcp"}}
    assert stored["session"] is True, "the stored config is the author's; session/memory are run-time options"
    assert first["a2a_url"].endswith(f"/a2a/agents/{first['id']}")
    second = await create(config={**echo_config, "description": "Echoes tasks loudly."})
    assert second["id"] == first["id"] and len(postgrest.rows) == 1
    listed = await listing()
    assert listed[0]["id"] == harness_agents.RESEARCH_SPECIALIST_ID
    assert [item["description"] for item in listed[1:]] == ["Echoes tasks loudly."]
    with pytest.raises(ModuleNotFoundError):  # the harness's own loader error reaches the model unchanged
        await create(config={**echo_config, "tools": [{"module": "./research/no_such_tool.py", "export": "x"}]})
    assert len(postgrest.rows) == 1, "a definition the harness cannot construct is never saved"
    with pytest.raises(SignInRequired):
        await create_harness_tools("default", table=table)[0](config=echo_config)


@pytest.mark.asyncio
async def test_ron_providers_are_built_by_build_model_and_passed_as_the_model_instance(table, echo_config, monkeypatch, tmp_path):
    from strands.models import Model

    from agent.api.core import panel_agent
    from agent.api.core.harness_agents import build_specialist

    built = []

    class RonModel(Model):
        def get_config(self):
            return {"model_id": "ron", "stateful": False}

        def update_config(self, **kwargs):
            pass

        async def structured_output(self, *args, **kwargs):
            raise NotImplementedError
            yield

        async def stream(self, *args, **kwargs):
            raise NotImplementedError
            yield

    def build_model(provider, model_id, *args, **kwargs):
        built.append((provider, model_id))
        return RonModel()

    monkeypatch.setattr(panel_agent, "build_model", build_model)
    monkeypatch.setattr(panel_agent, "default_selection", lambda: ("mistral", "mistral-large-latest"))
    config = {key: value for key, value in echo_config.items() if key != "modelModule"}
    agent = build_specialist({**config, "model": "mistral/mistral-large-latest"}, OWNER, connect_mcp=False)
    assert isinstance(agent.model, RonModel) and built == [("mistral", "mistral-large-latest")]
    assert "use_skill" in agent.tool_names, "every specialist carries the use_skill agent tool"
    agent.cleanup()
    stored = await create_harness_tools(OWNER, table=table)[0](config=config)
    assert stored["config"]["model"] == "mistral/mistral-large-latest", "an omitted model is Ron's default provider"


@pytest.mark.asyncio
async def test_stored_specialist_runs_in_process_and_connect_mcp_false_skips_clients(table, echo_config, monkeypatch):
    from agent.api.core import connections, mcp_apps, panel_browser, ren_mcp, web_tools

    mcp_calls: list[str] = []

    def forbid(label: str):
        def _stub(*_args: Any, **_kwargs: Any) -> list[Any]:
            mcp_calls.append(label)
            return []
        return _stub

    monkeypatch.setattr(web_tools, "hosted_web_clients", forbid("hosted_web"))
    monkeypatch.setattr(connections, "connection_clients", forbid("connections"))
    monkeypatch.setattr(mcp_apps, "mcp_app_clients", forbid("mcp_apps"))
    monkeypatch.setattr(ren_mcp, "local_computer_clients", forbid("local_computer"))
    monkeypatch.setattr(panel_browser, "browser_client_factory", lambda *_a, **_k: forbid("browser"))

    from strands_harness import define_harness_agent_config

    config_with_mcp = define_harness_agent_config({
        **echo_config,
        "mcpServers": {
            "user_browser": {"command": "electron-playwright-mcp"},
            "remote_docs": {"url": "https://example.invalid/mcp"},
        },
    })
    agent = harness_agents.build_specialist(config_with_mcp, OWNER, connect_mcp=False)
    try:
        assert mcp_calls == [], "build_specialist(..., connect_mcp=False) must skip every MCP client factory"
    finally:
        agent.cleanup()

    create, _listing, call_spec = create_harness_tools(OWNER, table=table)
    created = await create(config=echo_config)
    mcp_calls.clear()
    direct = await call_spec(agent_id=created["id"], message="direct specialist ping")
    assert direct["agent_id"] == created["id"]
    assert "specialist saw: direct specialist ping" in json.dumps(direct["message"])
    assert set(mcp_calls) >= {"hosted_web", "connections", "mcp_apps", "local_computer"}
    with pytest.raises(ValueError, match="was not found"):
        await call_spec(agent_id=str(uuid.uuid4()), message="nope")
    other_user_call = create_harness_tools("22222222-2222-4222-8222-222222222222", table=table)[2]
    with pytest.raises(ValueError, match="was not found"):
        await other_user_call(agent_id=created["id"], message="cross-tenant")


def test_panel_session_talks_to_a_stored_specialist_directly(table, echo_config, monkeypatch):
    """Agent picker: /chat with agent={kind: specialist} runs the stored harness agent as the session's agent."""
    from strands.models import Model

    from agent.api.core import harness_agents, threads
    from agent.api.endpoints import chat
    from agent.tests.test_panel_api import events, offline_api

    class PanelModel(Model):
        """The session's model (the picker's model step), not the config's echo module."""

        def __init__(self):
            self.prompts: list[str] = []

        def get_config(self):
            return {"model_id": "panel-picked"}

        def update_config(self, **kwargs):
            pass

        async def structured_output(self, *args, **kwargs):
            raise NotImplementedError
            yield

        async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
            self.prompts.append(system_prompt or "")
            text = "".join(block.get("text", "") for block in messages[-1]["content"])
            yield {"messageStart": {"role": "assistant"}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": f"specialist on {len(messages)} messages: {text}"}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "end_turn"}}

    created = asyncio.run(create_harness_tools(OWNER, table=table)[0](config=echo_config))
    model, built, projected = PanelModel(), [], []

    async def current_table():
        return table

    def build_model(provider, model_id, effort=None, **kwargs):
        built.append((provider, model_id, effort))
        return model

    async def flush(self):
        projected.append((self.session_id, self.destination, len(self._messages or [])))

    monkeypatch.setattr(harness_agents, "harness_table", current_table)
    monkeypatch.setattr(chat, "build_model", build_model)
    monkeypatch.setattr(threads.ThreadProjection, "flush", flush)

    async def scenario():
        async with offline_api(monkeypatch) as (client, manager, builds, agents, shell, threads_):
            body = {"session_id": "specialist-direct", "user_id": OWNER, "provider": "openai", "model": "offline",
                    "reasoning_effort": "high", "message": "brief me", "agent": {"kind": "specialist", "id": created["id"]}}
            first = [event for event in events(await client.post("/chat", json=body)) if event["type"] == "text_delta"]
            assert "specialist on 1 messages: brief me" in "".join(event["data"] for event in first)
            assert builds == [], "the panel composition is not built for a specialist"
            assert built == [("openai", "offline", "high")]
            assert "Echo the task." in model.prompts[0], "the specialist's own instructions"
            second = [event for event in events(await client.post("/chat", json={**body, "message": "and next"})) if event["type"] == "text_delta"]
            assert "specialist on 3 messages: and next" in "".join(event["data"] for event in second), "same native session"
            snapshot = (await client.get(f"/sessions/specialist-direct?user_id={OWNER}")).json()
            assert snapshot["selection"]["agent"] == {"kind": "specialist", "id": created["id"]}
            assert any(item[:2] == ("specialist-direct", "panel") for item in projected), "listed under Threads"
            missing = await client.post("/chat", json={**body, "session_id": "other", "agent": {"kind": "specialist", "id": str(uuid.uuid4())}})
            assert missing.status_code == 404
    asyncio.run(scenario())


def test_builtin_research_specialist_is_read_only_and_requires_citations() -> None:
    from strands.models import Model

    class StubModel(Model):
        def get_config(self):
            return {"model_id": "stub", "stateful": False}

        def update_config(self, **kwargs):
            pass

        async def structured_output(self, *args, **kwargs):
            raise NotImplementedError
            yield

        async def stream(self, *args, **kwargs):
            raise NotImplementedError
            yield

    agent = harness_agents.build_research_specialist("u1", model=StubModel(), connect_mcp=False)
    try:
        tools = set(agent.tool_registry.registry)
        assert {"read", "shell", "web_fetch", "subagent"} <= tools
        assert "write" not in tools
        assert "edit" not in tools
        assert "file:line" in (agent.system_prompt or "")
        assert "official documentation" in (agent.system_prompt or "").lower()
    finally:
        agent.cleanup()
