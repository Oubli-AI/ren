"""Tests for native MCP Apps host bridge in Oubli."""

from __future__ import annotations

import socket
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from fastmcp import FastMCP
from fastmcp.utilities.tests import run_server_in_process
from strands import Agent

from agent.api.core import config as app_config
from agent.api.core.mcp_apps import (
    McpAppRegistry,
    McpAppServerConfig,
    McpAppToolBinding,
    enrich_snapshot_messages,
    is_tool_visibility_app_only,
    tool_ui_resource_uri,
)
from agent.api.main import app


def test_tool_meta_visibility_and_uri_extraction() -> None:
    assert tool_ui_resource_uri({"ui": {"resourceUri": "ui://prefab/generative.html"}}) == "ui://prefab/generative.html"
    assert tool_ui_resource_uri({"ui/resourceUri": "ui://strands-ui/places-map.html"}) == "ui://strands-ui/places-map.html"
    assert tool_ui_resource_uri({"ui": {"resourceUri": "https://evil.example/x.html"}}) is None
    assert tool_ui_resource_uri(None) is None

    assert is_tool_visibility_app_only({"ui": {"visibility": ["app"]}}) is True
    assert is_tool_visibility_app_only({"ui": {"visibility": ["app", "model"]}}) is False
    assert is_tool_visibility_app_only({"ui": {"visibility": ["model"]}}) is False
    assert is_tool_visibility_app_only(None) is False


def test_registry_filter_describe_and_snapshot_enrichment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_config, "TELNYX_MCP_URL", "https://oubli-catolabs.fastmcp.app/mcp")
    monkeypatch.setattr(app_config, "TELNYX_MCP_AUTHORIZATION", "Bearer test-token")
    reg = McpAppRegistry()

    # Native MCPClient tool_filters callback records ui:// bindings and rejects app-only tools.
    reject = reg.filter_tool("telnyx")
    visible_tool = SimpleNamespace(
        tool_name="telnyx_messaging",
        mcp_tool=SimpleNamespace(
            name="messaging",
            meta={"ui": {"resourceUri": "ui://telnyx/messaging.html", "visibility": ["model", "app"]}},
        ),
    )
    app_only_tool = SimpleNamespace(
        tool_name="telnyx_internal_refresh",
        mcp_tool=SimpleNamespace(
            name="internal_refresh",
            meta={"ui": {"resourceUri": "ui://telnyx/messaging.html", "visibility": ["app"]}},
        ),
    )
    assert reject(visible_tool) is False  # type: ignore[arg-type]
    assert reject(app_only_tool) is True  # type: ignore[arg-type]

    assert reg.describe_tool_app("telnyx_messaging") == {
        "server": "telnyx",
        "toolName": "messaging",
        "resourceUri": "ui://telnyx/messaging.html",
    }
    assert reg.describe_tool_app(
        "telnyx_generate_prefab_ui",
        structured_content={"$prefab": {"version": "0.3"}, "view": {}},
    ) == {
        "server": "telnyx",
        "toolName": "generate_prefab_ui",
        "resourceUri": "ui://prefab/generative.html",
    }
    assert reg.describe_tool_app("shell", structured_content=None) is None

    messages = [
        {"role": "assistant", "content": [{"toolUse": {"toolUseId": "t1", "name": "telnyx_generate_prefab_ui", "input": {}}}]},
        {
            "role": "user",
            "content": [
                {
                    "toolResult": {
                        "toolUseId": "t1",
                        "status": "success",
                        "content": [{"text": "rendered"}],
                        "structuredContent": {"$prefab": {"version": "0.3"}, "view": {}},
                    }
                }
            ],
        },
    ]
    enriched = enrich_snapshot_messages(messages)
    tr = enriched[1]["content"][0]["toolResult"]
    assert tr["mcpApp"] == {
        "server": "telnyx",
        "toolName": "generate_prefab_ui",
        "resourceUri": "ui://prefab/generative.html",
    }


def test_mcp_apps_endpoints_validate_uri_and_server(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_config, "STRANDS_TOOLS_MCP_URL", "")
    monkeypatch.setattr(app_config, "GLOBE_MCP_URL", "")
    monkeypatch.setattr(app_config, "TELNYX_MCP_AUTHORIZATION", "")
    client = TestClient(app)

    resp = client.get("/mcp-apps/resource", params={"server": "telnyx", "uri": "https://example.com/a.html"})
    assert resp.status_code == 400

    resp = client.get("/mcp-apps/resource", params={"server": "missing-server", "uri": "ui://prefab/generative.html"})
    assert resp.status_code == 404

    resp = client.post("/mcp-apps/call-tool", json={"server": "missing-server", "name": "foo", "arguments": {}})
    assert resp.status_code == 404

    resp = client.get("/mcp-apps/status")
    assert resp.status_code == 200
    assert resp.json()["servers"] == {}


def test_server_config_headers_and_telnyx_directive(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = McpAppServerConfig(server_id="telnyx", url="https://oubli-catolabs.fastmcp.app/mcp", prefix="telnyx", token="secret")
    assert cfg.headers() == {"Authorization": "Bearer secret"}
    cfg_bearer = McpAppServerConfig(server_id="telnyx", url="https://oubli-catolabs.fastmcp.app/mcp", prefix="telnyx", token="Bearer secret")
    assert cfg_bearer.headers() == {"Authorization": "Bearer secret"}
    cfg_no_tok = McpAppServerConfig(server_id="strands-tools", url="http://127.0.0.1:8000/mcp", prefix="strands")
    assert cfg_no_tok.headers() is None

    monkeypatch.setattr(app_config, "TELNYX_MCP_AUTHORIZATION", "")
    reg = McpAppRegistry()
    assert reg.directive() == ""
    assert reg.clients() == []

    monkeypatch.setattr(app_config, "TELNYX_MCP_AUTHORIZATION", "Bearer test-token")
    assert "OubliTelnyxMCP" in reg.directive()
    assert app_config.TELNYX_FROM_NUMBER in reg.directive()
    assert len(reg.clients()) == 1


def test_globe_server_joins_when_its_url_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_config, "TELNYX_MCP_AUTHORIZATION", "")
    monkeypatch.setattr(app_config, "STRANDS_TOOLS_MCP_URL", "")
    monkeypatch.setattr(app_config, "GLOBE_MCP_URL", "")
    assert McpAppRegistry().get_server("globe") is None

    monkeypatch.setattr(app_config, "GLOBE_MCP_URL", "http://localhost:4173/mcp")
    cfg = McpAppRegistry().get_server("globe")
    assert cfg == McpAppServerConfig(server_id="globe", url="http://localhost:4173/mcp", prefix="globe")
    assert cfg.headers() is None


def test_globe_directive_names_the_app_and_carries_its_server_instructions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_config, "TELNYX_MCP_AUTHORIZATION", "")
    monkeypatch.setattr(app_config, "STRANDS_TOOLS_MCP_URL", "")
    monkeypatch.setattr(app_config, "GLOBE_MCP_URL", "")
    reg = McpAppRegistry()
    assert reg.globe_directive() == ""

    monkeypatch.setattr(app_config, "GLOBE_MCP_URL", "http://localhost:4173/mcp")
    monkeypatch.setattr(app_config, "GLOBE_APP_URL", "https://globe.example.org")
    notes = "Tools answer questions from God's Eye View's live public data."
    monkeypatch.setattr(McpAppRegistry, "_client", lambda self, cfg, *, wait: SimpleNamespace(server_instructions=notes))
    text = reg.directive()
    assert text.startswith("\n\n## God's Eye View\n")
    assert "`globe_show_in_gods_eye_view`" in text
    assert "is at https://globe.example.org, and your browser tools can open it." in text
    assert text.endswith(f'Its own notes: "{notes}"')

    monkeypatch.setattr(McpAppRegistry, "_client", lambda self, cfg, *, wait: SimpleNamespace(server_instructions=None))
    assert "Its own notes" not in reg.globe_directive()


def late_server(host: str, port: int) -> None:
    server = FastMCP("late")

    @server.tool
    def flights_near(place: str) -> str:
        return f"flights near {place}"

    server.run(transport="http", host=host, port=port, path="/mcp", show_banner=False)


def test_a_server_that_starts_after_this_one_joins_by_itself(monkeypatch: pytest.MonkeyPatch) -> None:
    """God's Eye View refuses the first connection after every restart; nothing asks for it here once it is up."""
    from agent.api.core import provider_clients

    with socket.create_server(("127.0.0.1", 0)) as free:
        port = free.getsockname()[1]
    monkeypatch.setattr(app_config, "TELNYX_MCP_AUTHORIZATION", "")
    monkeypatch.setattr(app_config, "STRANDS_TOOLS_MCP_URL", "")
    monkeypatch.setattr(app_config, "GLOBE_MCP_URL", f"http://127.0.0.1:{port}/mcp")
    reg = McpAppRegistry()
    try:
        assert provider_clients.connected_mcp_clients(reg.clients()) == [] and reg.connected() == []
        with run_server_in_process(late_server, host="127.0.0.1", port=port):
            deadline = time.monotonic() + 60
            while not any(map(provider_clients.mcp_client_connected, [
                    *provider_clients._mcp_clients.values(), *provider_clients._mcp_replacements.values()])):
                assert time.monotonic() < deadline, "never tried again"
                time.sleep(0.1)
            assert reg.connected() == ["globe"]
            agent = Agent(tools=provider_clients.connected_mcp_clients(reg.clients(wait=False)))
            assert agent.tool_names == ["globe_flights_near"]
            agent.cleanup()
    finally:
        provider_clients.close_mcp_clients()
