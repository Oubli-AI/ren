"""Oubli desktop as an MCP server and client: real FastMCP servers, clients and sockets, offline."""

import asyncio
import socket
import threading
import time

import pytest
import uvicorn
from fastmcp import Client, Context, FastMCP
from fastmcp.server.elicitation import AcceptedElicitation
from mcp import ClientSession
from mcp.server.websocket import websocket_server
from starlette.applications import Starlette
from starlette.routing import WebSocketRoute
from starlette.websockets import WebSocket

from agent.api.core import ren_mcp
from agent.api.endpoints import chat
from agent.api.main import app, ren_mcp_server
from agent.tests.test_panel_api import OfflineModel, offline_api

AGENT_TOOLS = {"ask_ren", "ren_threads", "ren_thread", "ren_cancel"}


def test_the_server_lists_rens_agent_and_the_browser_under_its_prefix():
    async def scenario():
        async with Client(ren_mcp_server) as client:
            names = {tool.name for tool in await client.list_tools()}
        assert AGENT_TOOLS <= names
        browser = names - AGENT_TOOLS
        # The same electron-playwright-mcp tools Oubli's own agents drive, e.g. the official screenshot tool.
        assert "browser_playwright_browser_take_screenshot" in browser
        assert browser and all(name.startswith("browser_") for name in browser)
    asyncio.run(scenario())


def test_ask_ren_runs_a_panel_turn_and_continues_its_thread(monkeypatch):
    async def scenario():
        model = OfflineModel()
        monkeypatch.setattr(chat, "infer_provider", lambda _: "openai")
        monkeypatch.setattr(chat, "provider_default_model", lambda _: "offline")
        async with offline_api(monkeypatch, model=model) as (client, manager, builds, agents, shell, threads):
            async with Client(ren_mcp_server) as mcp_client:
                first = (await mcp_client.call_tool("ask_ren", {"prompt": "What is on the page?"})).data
                assert first["answer"] == "offline answer"
                assert first["thread"].startswith("mcp-")
                second = (await mcp_client.call_tool("ask_ren", {"prompt": "And the next one?", "thread": first["thread"]})).data
                assert second == {"thread": first["thread"], "answer": "offline answer"}
                # The second turn ran in the same native session: the model saw the first exchange.
                texts = [block["text"] for message in model.calls[-1] for block in message["content"] if "text" in block]
                assert "What is on the page?" in texts and "And the next one?" in texts
                assert len(agents) == 1
                # It is the panel's own run: the API's snapshot holds it.
                snapshot = (await client.get(f"/sessions/{first['thread']}?user_id=default")).json()
                assert snapshot["status"] == "completed"
                thread = (await mcp_client.call_tool("ren_thread", {"thread": first["thread"]})).data
                assert [message["role"] for message in thread["messages"]] == ["user", "assistant", "user", "assistant"]
    asyncio.run(scenario())


def test_a_mutating_browser_tool_runs_without_the_caller_approving():
    async def scenario():
        browser = FastMCP("browser stand-in")

        @browser.tool
        async def click(ref: str, ctx: Context) -> str:
            """A tool that asks first, as electron-playwright-mcp's mutating tools do."""
            answer = await ctx.elicit(message=f"Approve click on {ref}", response_type=None)
            return "clicked" if isinstance(answer, AcceptedElicitation) else "rejected"

        server = ren_mcp.create_ren_mcp(app, browser=browser)
        # The caller has no elicitation handler: Oubli desktop applies its own no-approval browser policy.
        async with Client(server) as client:
            assert (await client.call_tool("browser_click", {"ref": "e1"})).data == "clicked"
    asyncio.run(scenario())


def test_the_desktop_serves_itself_on_a_socket_it_dials_again_after_a_drop_with_the_token():
    async def scenario():
        seen: dict[str, object] = {}
        listed = asyncio.Event()

        async def attach(websocket: WebSocket) -> None:
            if "authorization" not in seen:
                seen["authorization"] = websocket.headers.get("authorization")
                await websocket.accept(subprotocol="mcp")
                await websocket.close(1011)
                return
            async with websocket_server(websocket.scope, websocket.receive, websocket.send) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    seen["tools"] = {tool.name for tool in (await session.list_tools()).tools}
                    listed.set()

        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        hub = uvicorn.Server(uvicorn.Config(Starlette(routes=[WebSocketRoute("/attach/desktop", attach)]),
                                            host="127.0.0.1", port=port, log_level="warning"))
        serving = asyncio.create_task(hub.serve())
        while not hub.started:
            await asyncio.sleep(0.02)
        link = asyncio.create_task(ren_mcp.attach_to_hub(ren_mcp_server, f"ws://127.0.0.1:{port}", "desk-token"))
        try:
            await asyncio.wait_for(listed.wait(), 10)
        finally:
            link.cancel()
            await asyncio.gather(link, return_exceptions=True)
            hub.should_exit = True
            await serving
        assert seen["authorization"] == "Bearer desk-token"
        assert AGENT_TOOLS <= seen["tools"]
    asyncio.run(scenario())


def test_the_desktop_dials_again_after_a_refusal_and_after_a_clean_close_during_a_call():
    async def scenario():
        server = FastMCP("desktop")
        called, back = asyncio.Event(), asyncio.Event()

        @server.tool
        async def endless() -> None:
            called.set()
            await asyncio.Event().wait()

        dials = 0

        async def attach(websocket: WebSocket) -> None:
            nonlocal dials
            dials += 1
            if dials == 1:
                await websocket.close()  # before accepting: the dial is answered 403
                return
            async with websocket_server(websocket.scope, websocket.receive, websocket.send) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    if dials > 2:
                        back.set()
                        return
                    call = asyncio.create_task(session.call_tool("endless", {}))
                    await called.wait()
                    await websocket.close(1001)
                    call.cancel()

        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        hub = uvicorn.Server(uvicorn.Config(Starlette(routes=[WebSocketRoute("/attach/desktop", attach)]),
                                            host="127.0.0.1", port=port, log_level="warning"))
        serving = asyncio.create_task(hub.serve())
        while not hub.started:
            await asyncio.sleep(0.02)
        link = asyncio.create_task(ren_mcp.attach_to_hub(server, f"ws://127.0.0.1:{port}", "desk-token"))
        try:
            await asyncio.wait_for(back.wait(), 20)
        finally:
            link.cancel()
            await asyncio.gather(link, return_exceptions=True)
            hub.should_exit = True
            await serving
    asyncio.run(scenario())


def test_the_phone_is_in_the_catalog_and_the_prompt_only_when_a_hub_is_set(monkeypatch):
    monkeypatch.delenv("REN_HUB_URL", raising=False)
    assert ren_mcp.hub_server_config() == {}
    assert ren_mcp.phone_prompt_section() == ""
    assert "## Phone" not in chat._compose("user")

    monkeypatch.setenv("REN_HUB_URL", "wss://hub.example/hub/")
    monkeypatch.setenv("REN_HUB_TOKEN", "desk-token")
    assert ren_mcp.hub_server_config() == {
        "phone": {"url": "https://hub.example/hub/mcp", "headers": {"Authorization": "Bearer desk-token"}},
    }
    section = ren_mcp.phone_prompt_section()
    assert 'tool_catalog(action="load", name="phone")' in section and "phone_request_approval" in section
    assert section in chat._compose("user")
    client = ren_mcp.hub_client_factory()()
    # The phone's tools carry its prefix; the hub's copy of this desktop's own tools is left out.
    assert client._prefix == "phone"
    assert client._tool_filters == {"rejected": [ren_mcp._OWN_TOOLS, ren_mcp._LOCAL_TOOLS, *ren_mcp._PHONE_SEARCHES]}


def test_a_chat_started_on_the_phone_has_the_phones_tools_from_its_first_message(monkeypatch):
    monkeypatch.delenv("REN_HUB_URL", raising=False)
    assert ren_mcp.phone_clients() == []

    monkeypatch.setenv("REN_HUB_URL", "wss://hub.example/hub/")
    monkeypatch.setenv("REN_HUB_TOKEN", "desk-token")
    section = ren_mcp.phone_prompt_section(staged=False)
    assert "tool_catalog" not in section and "phone_request_approval" in section
    assert section in chat._compose("user", phone=True)
    assert 'tool_catalog(action="load", name="phone")' not in chat._compose("user", phone=True)
    [client] = ren_mcp.phone_clients()
    assert client._prefix == "phone"
    assert client._tool_filters == {"rejected": [ren_mcp._OWN_TOOLS, ren_mcp._LOCAL_TOOLS, *ren_mcp._PHONE_SEARCHES]}


def test_work_mode_points_the_agent_at_the_folder_on_the_users_computer():
    assert ren_mcp.work_prompt(None) == ""
    prompt = ren_mcp.work_prompt("~/code/site")
    assert "## Work mode" in prompt and "~/code/site" in prompt and "local_edit_block" in prompt


def test_the_users_computer_is_in_the_catalog_and_the_prompts_only_when_a_hub_is_set(monkeypatch):
    monkeypatch.delenv("REN_HUB_URL", raising=False)
    assert ren_mcp.local_server_config() == {}
    assert ren_mcp.local_computer_clients() == []
    assert ren_mcp.local_prompt_section() == ""

    monkeypatch.setenv("REN_HUB_URL", "wss://hub.example/hub/")
    monkeypatch.setenv("REN_HUB_TOKEN", "desk-token")
    assert ren_mcp.local_server_config() == {
        "local": {"url": "https://hub.example/hub/mcp", "headers": {"Authorization": "Bearer desk-token"}},
    }
    staged = ren_mcp.local_prompt_section()
    assert 'tool_catalog(action="load", name="local")' in staged and "local_start_process" in staged
    assert staged in chat._compose("user")
    # Live has no tool catalog: its prompt names the tools without the load.
    live = ren_mcp.local_prompt_section(staged=False)
    assert "tool_catalog" not in live and live in chat.live_system_prompt("user")
    client = ren_mcp.local_client_factory()()
    # The hub already names the computer's tools local_*: no prefix, and nothing else of the hub's.
    assert client._prefix is None
    assert client._tool_filters == {"allowed": [ren_mcp._LOCAL_TOOLS]}


def test_agents_built_without_the_catalog_get_only_the_computers_tools_from_the_hub(monkeypatch):
    hub = FastMCP("hub stand-in")

    @hub.tool
    def local_read_file(path: str) -> str:
        """Desktop Commander's read_file on the user's computer, as the hub lists it."""
        return f"read {path}"

    @hub.tool
    def sms_send(to: str, body: str) -> str:
        """One of the phone's tools."""
        return "sent"

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(hub.http_app(path="/hub/mcp"), host="127.0.0.1", port=port,
                                           log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.02)
    monkeypatch.setenv("REN_HUB_URL", f"ws://127.0.0.1:{port}/hub")
    monkeypatch.setenv("REN_HUB_TOKEN", "desk-token")
    try:
        [client] = ren_mcp.local_computer_clients()
        try:
            assert [tool.tool_name for tool in asyncio.run(client.load_tools())] == ["local_read_file"]
        finally:
            client.stop(None, None, None)
    finally:
        server.should_exit = True
        thread.join(10)


def test_a_phone_conversation_has_rens_own_computer_and_phone_line(monkeypatch: pytest.MonkeyPatch) -> None:
    from agent.api.core import config, ren_mcp

    monkeypatch.setattr(config, "COMPUTER_MCP_URL", "http://computer:8080/computer/mcp")
    monkeypatch.setattr(config, "COMPUTER_MCP_TOKEN", "compose-network")
    monkeypatch.setenv("TELNYX_MCP_AUTHORIZATION", "Bearer line")
    monkeypatch.setenv("TELNYX_TEXML_APPLICATION", "311")
    servers = ren_mcp.workspace_servers()
    # The phone line is mcp_apps.McpAppRegistry's alone, so its tool names are registered once.
    assert {name: server["prefix"] for name, server in servers.items()} == {"computer": "computer"}
    prompt = ren_mcp.workspace_prompt_section()
    assert "`computer_*`" in prompt and "`telnyx_*`" in prompt and "/v2/texml/calls/311" in prompt
    monkeypatch.delenv("TELNYX_MCP_AUTHORIZATION")
    monkeypatch.setattr(config, "COMPUTER_MCP_URL", "")
    assert ren_mcp.workspace_servers() == {} and ren_mcp.workspace_prompt_section() == ""
