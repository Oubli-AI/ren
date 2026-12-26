"""Context Agent: context items as native Markdown memory entries, its two tools, and /context."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from strands import Agent
from strands.models.model import Model
from strands.storage import InMemoryStorage
from strands.tools.mcp import MCPClient
from strands.tools.mcp.mcp_agent_tool import MCPAgentTool

from agent.api.core import context_agent as ctx
from agent.api.core import memory as mem
from agent.api.core import panel_storage
from agent.api.endpoints import context as context_endpoints


@pytest.fixture(autouse=True)
def storage(monkeypatch: pytest.MonkeyPatch) -> InMemoryStorage:
    backend = InMemoryStorage()
    monkeypatch.setattr(panel_storage, "_storage", backend)
    return backend


class ToolThenText(Model):
    """Scripted model: one tool call with the given input, then a short answer."""

    def __init__(self, name: str, tool_input: dict[str, Any]) -> None:
        self.name, self.tool_input = name, tool_input
        self.config: dict[str, Any] = {}

    def update_config(self, **config: Any) -> None:
        self.config.update(config)

    def get_config(self) -> dict[str, Any]:
        return {"model_id": "scripted", "stateful": False}

    async def structured_output(self, *args: Any, **kwargs: Any):  # type: ignore[override]
        raise NotImplementedError
        yield {}

    async def stream(self, messages: list[dict[str, Any]], *_: Any, **__: Any):
        done = any("toolResult" in block for message in messages for block in message["content"])
        yield {"messageStart": {"role": "assistant"}}
        if done:
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "Updated."}}}
        else:
            yield {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": "t1", "name": self.name}}}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps(self.tool_input)}}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn" if done else "tool_use"}}


def _tool_result(agent: Agent) -> dict[str, Any]:
    return next(block["toolResult"] for message in agent.messages for block in message["content"] if "toolResult" in block)


def test_items_are_markdown_entries_in_the_users_native_context_store() -> None:
    async def run() -> None:
        link = await ctx.add_item("u1", kind="link", title="Async Rust", body="Tokio runtimes and executors",
                                  source="https://tokio.rs/")
        await asyncio.sleep(0.002)
        shot = await ctx.add_item("u1", kind="screenshot", title="Checkout bug", data=b"\x89PNG\r\n",
                                  media_type="image/png", file_name="bug.png")
        assert [item["id"] for item in await ctx.list_items("u1")] == [shot["id"], link["id"]]
        item, markdown = await ctx.read_item("u1", link["id"])  # type: ignore[misc]
        assert markdown.startswith(f"# {link['id']} Async Rust\n") and "- source: https://tokio.rs/" in markdown
        assert item["kind"] == "link" and item["preview"] == "Tokio runtimes and executors"
        assert await ctx.read_file("u1", shot["id"]) == b"\x89PNG\r\n"
        # Every Ron agent's memory searches it natively; another user never sees it.
        search = next(t for t in mem.live_memory_tools("u1") if t.tool_name == "search_memory")
        found = await search(query="tokio executors")  # type: ignore[operator]
        assert any("Tokio runtimes" in entry["content"] for entry in found)
        assert await ctx.list_items("u2") == []
        assert await ctx.delete_item("u1", shot["id"]) and await ctx.read_file("u1", shot["id"]) is None
        assert [item["id"] for item in await ctx.list_items("u1")] == [link["id"]]

    asyncio.run(run())


def test_specialists_search_the_same_context_read_only() -> None:
    from agent.api.core.harness_agents import context_search_tools

    async def run() -> None:
        owner = "6f1c3c1e-0c1a-4c1e-9d55-0d6a2b5e9a11"
        await ctx.add_item(owner, kind="document", title="Launch plan", body="## Milestones\nBeta in March")
        tools = context_search_tools(owner)
        assert [tool.tool_name for tool in tools] == ["search_context"]
        found = await tools[0](query="beta milestones")  # type: ignore[operator]
        assert "Beta in March" in found[0]["content"]

    asyncio.run(run())


def test_update_interest_graph_returns_the_graph_as_a_json_tool_result() -> None:
    graph = [{"label": "Formula 1", "weight": 0.9, "category": "entertainment", "reason": "five race pages"},
             {"label": "formula 1", "weight": 0.2, "category": "entertainment"},
             {"label": "Home espresso", "weight": 0.55, "category": "other"}]
    agent = Agent(model=ToolThenText("update_interest_graph", {"interests": graph}),
                  tools=ctx.context_agent_tools("default"), callback_handler=None)
    agent("[browsing] ...")
    result = _tool_result(agent)
    assert result["status"] == "success"
    interests = ctx.interest_graph_from_result(result["content"])
    assert [item["label"] for item in interests] == ["Formula 1", "Home espresso"]


def test_recommend_agent_returns_a_recommendation_with_an_id() -> None:
    agent = Agent(model=ToolThenText("recommend_agent", {
        "name": "Race Weekend Briefer", "description": "Briefs you before every F1 session.",
        "interest": "Formula 1", "rationale": "You read race previews daily.", "tools": ["brave_news_search"],
        "every": "week", "weekday": 4, "time": "18:00", "timezone": "America/Los_Angeles"}),
        tools=ctx.context_agent_tools("default"), callback_handler=None)
    agent("[browsing] ...")
    payload = _tool_result(agent)["content"][0]["json"]["agent_recommendation"]
    assert payload["id"].startswith("rec-") and payload["name"] == "Race Weekend Briefer"
    assert payload["tools"] == ["brave_news_search"] and payload["skills"] == []
    assert payload["cadence"] == {"every": "week", "hours": 24, "time": "18:00", "weekday": 4,
                                  "timezone": "America/Los_Angeles"}


def test_prompt_names_the_agent_tools_mcp_server_only_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RON_AGENT_TOOLS_MCP_URL", raising=False)
    assert "ron_tools" not in ctx.context_agent_prompt("u1")
    monkeypatch.setenv("RON_AGENT_TOOLS_MCP_URL", "https://tools.example.com/mcp")
    assert '"ron_tools": {"url": "https://tools.example.com/mcp"' in ctx.context_agent_prompt("u1")


def test_opencode_and_the_computer_join_only_when_the_computer_is_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ctx.app_config, "COMPUTER_MCP_URL", "")
    monkeypatch.setattr(ctx.app_config, "COMPUTER_MCP_TOKEN", "")
    assert "opencode run" not in ctx.context_agent_prompt("u1")
    names = [t.tool_name for t in ctx.context_agent_tools("default")]
    assert names == ["update_interest_graph", "recommend_agent", "recommend_project", "draft_reply", "schedule_agent"]
    monkeypatch.setattr(ctx.app_config, "COMPUTER_MCP_URL", "https://computer.example.com/mcp")
    monkeypatch.setattr(ctx.app_config, "COMPUTER_MCP_TOKEN", "token")
    # The app tools are always there once the computer is configured (Tim, 2026-12-24); the computer's client joins the
    # agent only once connected, so no turn waits on it (Tim, 2026-12-23; provider_clients.connected_mcp_clients).
    from agent.api.core import provider_clients
    offline = ctx.context_agent_tools("default")
    assert [t.tool_name for t in offline if not isinstance(t, MCPClient)] == [
        *names, "recommend_app", "register_application"]
    assert provider_clients.connected_mcp_clients(offline) == [t for t in offline if not isinstance(t, MCPClient)]
    monkeypatch.setattr(provider_clients, "mcp_client_connected", lambda client: True)
    assert "REN_USER_ID=u1 opencode run --standalone --auto" in ctx.context_agent_prompt("u1")
    assert 'Collaborating with OpenCode on "[review]"' in ctx.context_agent_prompt("u1")
    # Desktop Commander joins as its own unstarted MCPClient, which the panel agent's catalog owns and starts; the panel
    # refuses tools of a client it doesn't own, which failed every Context Agent turn with 422 once the computer was set.
    tools = ctx.context_agent_tools("default")
    clients = [value for value in tools if isinstance(value, MCPClient)]
    assert len(clients) == 1 and clients[0]._prefix == "computer"
    assert not any(isinstance(value, MCPAgentTool) for value in tools)
    names = [t.tool_name for t in tools if not isinstance(t, MCPClient)]
    assert "register_application" in names and "recommend_app" in names
    assert "[approve_app <id>]" in ctx.context_agent_prompt("u1")


def test_recommend_project_and_draft_reply_return_structured_tool_results() -> None:
    project = asyncio.run(ctx.recommend_project(
        name="Austin Half Marathon", key="ahm", description="Track training runs and travel with Dana.",
        interest="Running", rationale="You and Dana texted about race registration.",
        issues=["Register for race with Dana Kim", "Book Austin hotel"],
    ))
    rec = project["content"][0]["json"]["agent_recommendation"]
    assert rec["id"].startswith("rec-") and rec["kind"] == "project" and rec["key"] == "AHM"
    assert rec["issues"] == ["Register for race with Dana Kim", "Book Austin hotel"]

    reply = asyncio.run(ctx.draft_reply(
        sender="Dana Kim", app="Messages", incoming="Saturday 7am trail run?",
        draft="7am works! Meet at the trailhead?", notification_key="0|com.google.android.apps.messaging|42",
    ))
    draft = reply["content"][0]["json"]["reply_draft"]
    assert draft["id"].startswith("rpl-") and draft["sender"] == "Dana Kim" and draft["app"] == "Messages"
    assert draft["notification_key"] == "0|com.google.android.apps.messaging|42"
    with pytest.raises(ValueError):
        asyncio.run(ctx.draft_reply(sender="Dana", app="Messages", incoming="Hi", draft="Hey"))


def test_recommend_app_is_a_recommendation_with_its_kind() -> None:
    result = asyncio.run(ctx.recommend_app(name="Tide Log", kind="android", description="Logs tides.", interest="Surfing",
                                           rationale="Checks tides daily."))
    payload = result["content"][0]["json"]["agent_recommendation"]
    assert payload["id"].startswith("rec-") and payload["kind"] == "android" and payload["name"] == "Tide Log"


def test_an_android_app_s_apk_is_served_from_the_apps_dir(client: TestClient, monkeypatch: pytest.MonkeyPatch,
                                                          tmp_path: Any) -> None:
    user = "6f1c2d3e-4a5b-4c6d-8e7f-0123456789ab"
    monkeypatch.setattr(ctx, "APPS_DIR", str(tmp_path))
    apk = tmp_path / "tide" / "app-debug.apk"
    apk.parent.mkdir()
    apk.write_bytes(b"PK apk")
    register = ctx.register_application_tool(user)
    with pytest.raises(ValueError):
        asyncio.run(register(name="Tide", kind="android", location="/elsewhere/app.apk", description="Tides."))
    asyncio.run(register(name="Tide", kind="android", location=str(apk), description="Tides."))
    asyncio.run(register(name="Site", kind="web", location="https://site.vercel.app", description="A site.",
                         icon="https://site.vercel.app/icon.png"))
    listed = client.get("/context/applications", params={"user_id": user}).json()["applications"]
    site, tide = listed
    assert site["icon"] == "https://site.vercel.app/icon.png"
    response = client.get(f"/context/applications/{tide['id']}/apk", params={"user_id": user})
    assert response.status_code == 200 and response.content == b"PK apk"
    assert response.headers["content-type"] == "application/vnd.android.package-archive"
    assert client.get(f"/context/applications/{site['id']}/apk", params={"user_id": user}).status_code == 404
    apk.unlink()
    assert client.get(f"/context/applications/{tide['id']}/apk", params={"user_id": user}).status_code == 404


def test_registered_applications_list_newest_first_and_replace_by_name(client: TestClient,
                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ctx, "APPS_DIR", "/config/workspace")
    user = "6f1c2d3e-4a5b-4c6d-8e7f-0123456789ab"
    heard: list[ctx.Application] = []
    register = ctx.register_application_tool(user, heard.append)
    with pytest.raises(ValueError):
        asyncio.run(register(name="Tide", kind="web", location="/config/workspace/tide/dist", description="Tides."))
    asyncio.run(register(name="Tide", kind="web", location="https://tide-one.vercel.app", description="Tides."))
    asyncio.run(register(name="Pager", kind="android", location="/config/workspace/pager/app.apk", description="Pages."))
    asyncio.run(register(name="tide", kind="web", location="https://tide-two.vercel.app", description="Tides, v2."))
    listed = client.get("/context/applications", params={"user_id": user}).json()["applications"]
    assert [(item["name"], item["location"]) for item in listed] == [
        ("tide", "https://tide-two.vercel.app"), ("Pager", "/config/workspace/pager/app.apk")]
    assert [item.name for item in heard] == ["Tide", "Pager", "tide"]
    removed = client.delete(f"/context/applications/{listed[1]['id']}", params={"user_id": user}).json()
    assert [item["name"] for item in removed["applications"]] == ["tide"]
    assert client.delete("/context/applications/app-missing", params={"user_id": user}).status_code == 404


def test_schedule_agent_takes_the_scheduler_s_cadence() -> None:
    spec = ctx.schedule_agent_tool("default").tool_spec
    properties = spec["inputSchema"]["json"]["properties"]
    assert properties["every"]["enum"] == ["hours", "day", "weekdays", "week"]
    assert set(spec["inputSchema"]["json"]["required"]) == {"agent_id", "every", "task", "timezone"}


def test_thread_markdown_keeps_the_conversation_and_names_tools() -> None:
    markdown = ctx.thread_markdown([
        {"role": "user", "content": [{"text": "Find espresso grinders"}]},
        {"role": "assistant", "content": [{"reasoningContent": {"reasoningText": {"text": "hidden"}}},
                                          {"toolUse": {"name": "web_search", "input": {}, "toolUseId": "1"}}]},
        {"role": "user", "content": [{"toolResult": {"toolUseId": "1", "content": [{"text": "raw"}]}}]},
        {"role": "assistant", "content": [{"text": "The Niche Zero is quiet."}]},
    ])
    assert markdown == ("**User:** Find espresso grinders\n\n**Oubli:** _Used tool `web_search`._\n\n"
                        "**Oubli:** The Niche Zero is quiet.")


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.include_router(context_endpoints.router)
    return TestClient(app)


def test_context_api_round_trip(client: TestClient) -> None:
    created = client.post("/context/items", json={"user_id": "u1", "kind": "selection", "title": "Quote",
                                                   "text": "Simplicity is prerequisite for reliability.",
                                                   "url": "http://example.com/essay"})
    assert created.status_code == 200, created.text
    text_item = created.json()["item"]
    uploaded = client.post("/context/files", data={"user_id": "u1", "kind": "recording", "title": "Repro"},
                           files={"file": ("repro.webm", b"webm-bytes", "video/webm")})
    assert uploaded.status_code == 200, uploaded.text
    file_item = uploaded.json()["item"]
    assert file_item["file"] == {"media_type": "video/webm", "size": 10, "name": "repro.webm"}
    listed = client.get("/context/items", params={"user_id": "u1"}).json()["items"]
    assert [item["id"] for item in listed] == [file_item["id"], text_item["id"]]
    body = client.get(f"/context/items/{file_item['id']}/file", params={"user_id": "u1"})
    assert body.content == b"webm-bytes" and body.headers["content-type"] == "video/webm"
    assert body.headers["content-disposition"].startswith("inline;") and body.headers["x-content-type-options"] == "nosniff"
    assert "Origin" in body.headers["vary"]
    page = client.post("/context/files", data={"user_id": "u1", "kind": "file"},
                       files={"file": ("x.html", b"<script>fetch('/chat')</script>", "text/html")}).json()["item"]
    served = client.get(f"/context/items/{page['id']}/file", params={"user_id": "u1"})
    assert served.headers["content-disposition"].startswith("attachment;")
    assert served.headers["content-security-policy"].startswith("sandbox")
    detail = client.get(f"/context/items/{text_item['id']}", params={"user_id": "u1"}).json()
    assert "Simplicity is prerequisite" in detail["markdown"]
    assert client.get(f"/context/items/{text_item['id']}", params={"user_id": "u2"}).status_code == 404
    assert client.delete(f"/context/items/{file_item['id']}", params={"user_id": "u1"}).json() == {"deleted": file_item["id"]}
    assert client.get(f"/context/items/{file_item['id']}/file", params={"user_id": "u1"}).status_code == 404


def test_context_api_rejects_empty_items_and_guest_agent_listing(client: TestClient) -> None:
    assert client.post("/context/items", json={"user_id": "u1", "kind": "note"}).status_code == 422
    assert client.post("/context/items", json={"user_id": "u1", "kind": "thread"}).status_code == 422
    assert client.post("/context/files", data={"user_id": "u1"}, files={"file": ("a.bin", b"", "x/y")}).status_code == 422
    assert client.get("/context/items/not-an-id", params={"user_id": "u1"}).status_code == 404
    assert client.get("/context/agents", params={"user_id": "default"}).json() == {"agents": [], "sign_in_required": True}


def test_profile_follows_the_account_and_keeps_the_newer_save(client: TestClient) -> None:
    user = "6f1c2d3e-4a5b-4c6d-8e7f-0123456789ab"
    assert client.get("/context/profile", params={"user_id": user}).json() == {"profile": None}
    profile = {
        "onboarding": {"answers": [{"question": "What topics are you most interested in?", "answer": "AI, F1"}], "isComplete": True},
        "interests": {"nodes": [{"id": "n1", "label": "AI", "weight": 0.9, "category": "ai", "source": "onboarding", "lastUpdated": 1}],
                      "connections": [{"id": "n1-n2", "from": "n1", "to": "n2", "strength": 0.5}], "isInitialized": True},
        "updated_at": 2000,
    }
    saved = client.put("/context/profile", json={"user_id": user, "profile": profile})
    assert saved.status_code == 200, saved.text
    read = client.get("/context/profile", params={"user_id": user}).json()["profile"]
    assert read["onboarding"]["isComplete"] is True and read["interests"]["connections"][0]["from"] == "n1"
    older = {**profile, "onboarding": {"answers": [], "isComplete": False}, "updated_at": 1000}
    assert client.put("/context/profile", json={"user_id": user, "profile": older}).json()["profile"]["updated_at"] == 2000
    assert client.get("/context/profile", params={"user_id": user}).json()["profile"]["onboarding"]["isComplete"] is True
    assert client.get("/context/profile", params={"user_id": "default"}).status_code == 401
    assert client.put("/context/profile", json={"user_id": "default", "profile": profile}).status_code == 401
    assert client.put("/context/profile", json={"user_id": user, "profile": {**profile, "extra": 1}}).status_code == 422


def test_a_pending_dream_shows_before_and_after_and_reaches_memory_only_when_approved(client: TestClient) -> None:
    from agent.api.core import dreaming

    assert client.get("/context/dream", params={"user_id": "u1"}).json() == {"dream": None}
    storage = panel_storage.get_user_session_storage("u1")
    version = "20261117T201500123456"
    asyncio.run(storage.write("memory/brain/panel/old.md", b"# Old"))
    asyncio.run(storage.write(f"memory/dreams/{version}.json", json.dumps({"status": "pending", "applied": [], "topics": {
        "memory/brain/panel/travel.md": {"before": None, "after": "# Travel\nThe user flies from SLC."},
        "memory/brain/panel/old.md": {"before": "# Old", "after": None}}}).encode()))
    dream = client.get("/context/dream", params={"user_id": "u1"}).json()["dream"]
    assert dream == {"version": version, "checkup": False, "topics": [
        {"key": "memory/brain/panel/travel.md", "text": "# Travel\nThe user flies from SLC.", "before": None},
        {"key": "memory/brain/panel/old.md", "text": None, "before": "# Old"}]}
    assert asyncio.run(storage.read("memory/brain/panel/travel.md")) is None  # nothing reaches memory before review
    review = {"user_id": "u1", "topics": [{"key": "memory/brain/panel/travel.md", "right": False, "comment": "Ogden"},
                                          {"key": "memory/brain/panel/old.md", "right": True}]}
    assert client.post(f"/context/dream/{version}", json=review).json() == {
        "reviewed": version, "applied": ["memory/brain/panel/old.md"]}
    assert client.get("/context/dream", params={"user_id": "u1"}).json() == {"dream": None}
    assert asyncio.run(storage.read("memory/brain/panel/old.md")) is None
    assert asyncio.run(storage.read("memory/brain/panel/travel.md")) is None
    notes = asyncio.run(dreaming.Journal("u1", dreaming.DREAMING).notes())
    assert "- memory/brain/panel/travel.md: wrong. Ogden\n- memory/brain/panel/old.md: right" in notes
    assert client.post("/context/dream/latest", json=review).status_code == 422
    assert client.post(f"/context/dream/{version}", json={"topics": [{"key": "../x", "right": True}]}).status_code == 422
    # A version an agent's memory write replaced is gone: the review says so instead of applying nothing in silence.
    assert client.post("/context/dream/20261117T201500999999", json=review).status_code == 409


def test_context_agent_documents_phone_logs_in_the_background_via_native_harness_sdk_journal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Context Agent uses harness-sdk BackgroundTasksConfig(always=['journal']) + MemoryStore.get_tools() directly."""
    from agent.api.core import dreaming, panel_agent

    class JournalInBackgroundModel(Model):
        def __init__(self) -> None:
            self.calls = 0

        def get_config(self) -> dict[str, Any]:
            return {"model_id": "scripted", "stateful": False}

        def update_config(self, **_: Any) -> None:
            pass

        async def structured_output(self, *args: Any, **kwargs: Any):  # type: ignore[override]
            raise NotImplementedError
            yield {}

        async def stream(self, messages: list[dict[str, Any]], *_: Any, **__: Any):
            self.calls += 1
            yield {"messageStart": {"role": "assistant"}}
            if self.calls == 1:
                entry = {"entry": "Phone logs: WhatsApp 38s (3 opens), call with Dana Kim (195s), SMS about 7am run."}
                yield {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": "j1", "name": "journal"}}}}
                yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps(entry)}}}}
                yield {"contentBlockStop": {"contentBlockIndex": 0}}
                yield {"messageStop": {"stopReason": "tool_use"}}
                return
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "Logged."}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
            yield {"messageStop": {"stopReason": "end_turn"}}

    monkeypatch.setattr(dreaming, "_marked", {})
    monkeypatch.setattr(panel_agent, "build_model", lambda *_a, **_kw: JournalInBackgroundModel())
    monkeypatch.setattr(panel_agent, "provider_api_key", lambda *_: "offline")

    async def run() -> None:
        agent = panel_agent.create_panel_agent(
            provider="mistral", model_id="offline", session_id="ctx-bg", user_id="u1",
            system_prompt=ctx.context_agent_prompt("u1"), extra_tools=ctx.context_agent_tools("u1"),
            runtime_options={"background_tasks": {"always": ["journal"], "agentic": ["*"], "wait_for_completion": True}},
            agent_scope="context",
        )
        try:
            assert agent._background_tasks is not None
            assert agent._background_tasks._policy.get("journal") == "always"
            await agent.invoke_async("[phone] WhatsApp 38s, call with Dana Kim")
            dispatched = json.dumps(agent.messages)
            assert "Background task dispatched." in dispatched
            assert "strands_manage_background_task" in dispatched
            notes = await dreaming.Journal("u1", "context").notes()
            assert "WhatsApp 38s (3 opens), call with Dana Kim (195s)" in notes
        finally:
            agent.cleanup()

    asyncio.run(run())


def test_a_page_pins_under_applications_and_replaces_its_own_pin(client: TestClient) -> None:
    user = "6f1c2d3e-4a5b-4c6d-8e7f-0123456789ab"
    pin = {"user_id": user, "name": "Budget", "location": "ron://documents/3b1e"}
    assert client.post("/context/applications", json={**pin, "location": "https://elsewhere.example"}).status_code == 422
    first = client.post("/context/applications", json=pin).json()["application"]
    assert (first["kind"], first["location"]) == ("web", "ron://documents/3b1e")
    client.post("/context/applications", json={**pin, "name": "Budget 2027"})
    listed = client.get("/context/applications", params={"user_id": user}).json()["applications"]
    assert [item["name"] for item in listed] == ["Budget 2027"]


class _Hub:
    """The hub's MCPClient as check_phone uses it: started, one direct call_tool_async, stopped."""

    def __init__(self, answer: dict[str, Any], status: str = "success") -> None:
        self.answer, self.status, self.calls, self.open = answer, status, [], False

    def start(self) -> None:
        self.open = True

    def stop(self, *_: object) -> None:
        self.open = False

    async def call_tool_async(self, tool_use_id: str, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        assert self.open
        self.calls.append((name, arguments))
        return {"toolUseId": tool_use_id, "status": self.status, "content": [{"text": json.dumps(self.answer)}]}


class _Runtime:
    def __init__(self, existing: Any = None) -> None:
        self.existing, self.started = existing, []

    async def get(self, user_id: str, session_id: str) -> Any:
        return self.existing

    async def start(self, user_id: str, session_id: str, message: str, **kwargs: Any) -> None:
        self.started.append((user_id, session_id, message, kwargs))


class _Scheduler:
    def __init__(self, manager: _Runtime) -> None:
        self.manager = manager


def _phone(monkeypatch: pytest.MonkeyPatch, tmp_path: Any, hub: _Hub, *, enabled: bool = True) -> None:
    from agent.api.core import panel_agent, ren_mcp

    monkeypatch.setattr(ctx.app_config, "SESSION_STORAGE_DIR", tmp_path)
    monkeypatch.setattr(ctx.app_config, "CONTEXT_PHONE_CHECKS", enabled)
    monkeypatch.setattr(ren_mcp, "hub_server_config", lambda: {"phone": {"url": "wss://hub"}})
    monkeypatch.setattr(ren_mcp, "hub_client_factory", lambda: lambda: hub)
    monkeypatch.setattr(panel_agent, "default_selection", lambda: ("mistral", "mistral-5-flash"))


QUIET = {"user_id": "u1", "since": 0, "until": 5000, "notifications": [], "notifications_removed": [], "actions": [],
         "screens": [], "locations": [], "apps": [], "device": [], "calls": [], "sms": [], "mms": [], "photos": [], "videos": [],
         "location": {"latitude": 40.7}, "steps": {"steps_since_restart": 12}, "not_allowed": []}


def test_the_phone_check_is_off_until_switched_on(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    hub, runtime = _Hub(QUIET), _Runtime()
    _phone(monkeypatch, tmp_path, hub, enabled=False)
    assert asyncio.run(ctx.check_phone(_Scheduler(runtime))) == 0
    assert hub.calls == [] and not (tmp_path / "context-phone.json").exists()


def test_a_quiet_phone_runs_no_model_and_moves_the_marker(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    hub, runtime = _Hub(QUIET), _Runtime()
    _phone(monkeypatch, tmp_path, hub)
    assert asyncio.run(ctx.check_phone(_Scheduler(runtime))) == 0
    assert hub.calls == [("activity_since", {"since": 0})] and not hub.open
    assert runtime.started == []
    state = ctx.phone_check_state()
    assert state["since"] == 5000 and state["next"] > 0
    # Not due again until the hour is up.
    assert asyncio.run(ctx.check_phone(_Scheduler(runtime))) == 0
    assert len(hub.calls) == 1


def test_news_on_the_phone_wakes_that_users_context_agent(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    news = {**QUIET, "notifications": [{"app": "Messages", "title": "Dana", "text": "Run at 7?"}]}
    hub, runtime = _Hub(news), _Runtime()
    _phone(monkeypatch, tmp_path, hub)
    assert asyncio.run(ctx.check_phone(_Scheduler(runtime))) == 1
    [(user_id, session_id, message, kwargs)] = runtime.started
    assert (user_id, session_id) == ("u1", "context-u1")
    assert message.startswith("[phone]") and "phone_activity_since(since=0)" in message
    assert kwargs["selection"] == {"destination": "context", "provider": "mistral", "model_id": "mistral-5-flash",
                                   "reasoning_effort": None, "browser": "cloud"}
    assert ctx.phone_check_state()["since"] == 5000


@pytest.mark.parametrize("kind", ["notifications_removed", "screens", "locations", "device", "mms", "videos"])
def test_every_logged_event_wakes_the_context_agent(monkeypatch: pytest.MonkeyPatch, tmp_path: Any, kind: str) -> None:
    hub, runtime = _Hub({**QUIET, kind: [{"at": "2026-12-26T03:00:00Z"}]}), _Runtime()
    _phone(monkeypatch, tmp_path, hub)
    assert asyncio.run(ctx.check_phone(_Scheduler(runtime))) == 1


def test_an_existing_conversation_keeps_its_selection(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    news = {**QUIET, "sms": [{"from": "Dana", "text": "hi"}]}
    hub = _Hub(news)
    runtime = _Runtime(existing=type("Run", (), {"active": False})())
    _phone(monkeypatch, tmp_path, hub)
    assert asyncio.run(ctx.check_phone(_Scheduler(runtime))) == 1
    assert runtime.started[0][3]["selection"] is None and runtime.started[0][3]["options"] is None


def test_a_busy_agent_or_an_unread_phone_keeps_the_marker(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    news = {**QUIET, "actions": [{"kind": "tap", "text": "Send"}]}
    runtime = _Runtime(existing=type("Run", (), {"active": True})())
    _phone(monkeypatch, tmp_path, _Hub(news))
    assert asyncio.run(ctx.check_phone(_Scheduler(runtime))) == 0
    assert runtime.started == [] and ctx.phone_check_state()["since"] == 0
    (tmp_path / "context-phone.json").unlink()
    _phone(monkeypatch, tmp_path, _Hub({}, status="error"))
    assert asyncio.run(ctx.check_phone(_Scheduler(_Runtime()))) == 0
    assert ctx.phone_check_state()["since"] == 0
    # A phone signed out of Oubli has no Context Agent to wake.
    (tmp_path / "context-phone.json").unlink()
    _phone(monkeypatch, tmp_path, _Hub({**news, "user_id": ""}))
    assert asyncio.run(ctx.check_phone(_Scheduler(_Runtime()))) == 0
    assert ctx.phone_check_state()["since"] == 0
