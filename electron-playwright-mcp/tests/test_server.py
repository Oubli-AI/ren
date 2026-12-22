from __future__ import annotations

import json
import base64
from pathlib import Path

import pytest
import httpx
from fastmcp import Client, FastMCP
from fastmcp.client.elicitation import ElicitResult
from fastmcp.exceptions import ToolError

from electron_playwright_mcp.server import ApprovalRequiredMiddleware, create_mcp


PACKAGE_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
async def client():
    async with Client(create_mcp(require_approval=True)) as fastmcp_client:
        yield fastmcp_client


async def test_exposes_all_three_openapi_surfaces_as_namespaced_tools(client: Client) -> None:
    tools = await client.list_tools()
    tool_names = {tool.name for tool in tools}

    assert "request_approval" in tool_names
    assert len([name for name in tool_names if name.startswith("cdp_")]) == 3
    assert len([name for name in tool_names if name.startswith("electron_")]) == 9
    assert len([name for name in tool_names if name.startswith("playwright_")]) == 31
    assert "playwright_browser_snapshot" in tool_names
    assert not any("Open_a_new_tab" in name for name in tool_names)
    assert not any("loadURL" in name or "Create_a_new_BrowserWindow" in name for name in tool_names)


async def test_openapi_route_maps_classify_read_and_mutating_tools(client: Client) -> None:
    tools = {tool.name: tool for tool in await client.list_tools()}

    cdp_tools = [tool for name, tool in tools.items() if name.startswith("cdp_")]
    electron_tools = [tool for name, tool in tools.items() if name.startswith("electron_")]
    playwright_tools = [tool for name, tool in tools.items() if name.startswith("playwright_")]

    assert any("read" in _fastmcp_tags(tool) for tool in cdp_tools)
    assert not any("mutation" in _fastmcp_tags(tool) for tool in cdp_tools)
    assert any("read" in _fastmcp_tags(tool) for tool in electron_tools)
    assert any("mutation" in _fastmcp_tags(tool) for tool in electron_tools)
    assert any("read" in _fastmcp_tags(tool) for tool in playwright_tools)
    assert any("mutation" in _fastmcp_tags(tool) for tool in playwright_tools)


async def test_generated_mutating_openapi_tools_require_user_approval() -> None:
    async def reject_approval(message, response_type, params, context):
        return ElicitResult(action="decline")

    async with Client(create_mcp(require_approval=True), elicitation_handler=reject_approval) as fastmcp_client:
        with pytest.raises(ToolError, match="Browser automation action rejected"):
            await fastmcp_client.call_tool(
                "playwright_browser_navigate",
                {"url": "https://example.com"},
            )


async def test_approval_required_middleware_resumes_after_acceptance() -> None:
    gated_mcp = FastMCP(
        "approval-test",
        middleware=[ApprovalRequiredMiddleware()],
    )

    @gated_mcp.tool(tags={"approval-required"})
    def mutating_tool() -> str:
        return "approved"

    async def approve(message, response_type, params, context):
        return ElicitResult(action="accept")

    async with Client(gated_mcp, elicitation_handler=approve) as fastmcp_client:
        result = await fastmcp_client.call_tool("mutating_tool", {})

    assert result.data == "approved"


def test_fastmcp_project_config_is_portable() -> None:
    config = json.loads((PACKAGE_ROOT / "fastmcp.json").read_text())
    mcp_config = json.loads((PACKAGE_ROOT / "mcp.json").read_text())

    assert config["source"]["path"] == "src/electron_playwright_mcp/server.py"
    assert config["source"]["entrypoint"] == "mcp"
    assert config["environment"]["project"] == "."
    assert config["environment"]["editable"] == ["."]
    assert config["deployment"]["transport"] == "stdio"

    rendered = json.dumps(config)
    assert "/Users/" not in rendered
    assert "Downloads" not in rendered

    rendered_mcp_config = json.dumps(mcp_config)
    assert "/Users/" not in rendered_mcp_config
    assert "Downloads" not in rendered_mcp_config
    assert mcp_config["mcpServers"]["electron-playwright-mcp"]["command"] == "uvx"
    assert mcp_config["mcpServers"]["electron-playwright-mcp"]["args"] == [
        "--from",
        "electron-playwright-mcp",
        "electron-playwright-mcp",
    ]


def _fastmcp_tags(tool) -> set[str]:
    return set(((tool.meta or {}).get("fastmcp") or {}).get("tags") or [])


async def test_screenshot_is_image_content_not_base64_text(client, monkeypatch):
    import electron_playwright_mcp.server as server

    data = base64.b64encode(b"\xff\xd8\xff\xe0fixture").decode()
    real_client = httpx.AsyncClient

    def respond(request):
        body = json.loads(request.content)
        assert body["includeBase64"] is True
        assert body["format"] == "jpeg"
        assert body["quality"] == 80
        assert body["fullPage"] is False
        return httpx.Response(200, json={"status": "captured", "data": data, "mimeType": "image/jpeg"})

    monkeypatch.setattr(server.httpx, "AsyncClient", lambda **kwargs: real_client(
        **kwargs, transport=httpx.MockTransport(respond)))
    result = await client.call_tool("playwright_browser_take_screenshot", {})
    assert [block.type for block in result.content] == ["text", "image"]
    assert data not in result.content[0].text
    assert result.content[1].data == data
    assert result.content[1].mimeType == "image/jpeg"


@pytest.mark.parametrize(("fmt", "payload_bytes", "mime"), [
    ("png", b"\x89PNG\r\n\x1a\nfixture", "image/png"),
    ("webp", b"RIFF\x00\x00\x00\x00WEBP", "image/webp"),
])
async def test_screenshot_supports_png_webp_and_full_page(client, monkeypatch, fmt, payload_bytes, mime):
    import electron_playwright_mcp.server as server

    data = base64.b64encode(payload_bytes).decode()
    real_client = httpx.AsyncClient

    def respond(request):
        body = json.loads(request.content)
        assert body["format"] == fmt
        assert body["fullPage"] is True
        return httpx.Response(200, json={"status": "captured", "data": data, "mimeType": mime})

    monkeypatch.setattr(server.httpx, "AsyncClient", lambda **kwargs: real_client(
        **kwargs, transport=httpx.MockTransport(respond)))
    result = await client.call_tool("playwright_browser_take_screenshot", {"format": fmt, "full_page": True})
    assert result.content[1].mimeType == mime


async def test_screenshot_does_not_claim_success_without_image(client, monkeypatch):
    import electron_playwright_mcp.server as server

    real_client = httpx.AsyncClient
    monkeypatch.setattr(server.httpx, "AsyncClient", lambda **kwargs: real_client(
        **kwargs, transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"path": "/tmp/only-path.png"}))
    ))
    with pytest.raises(ToolError, match="no screenshot image"):
        await client.call_tool("playwright_browser_take_screenshot", {})


@pytest.mark.parametrize(("data", "message"), [
    ("not valid base64!", "invalid screenshot data"),
    (base64.b64encode(b"not a JPEG").decode(), "invalid image/jpeg screenshot"),
])
async def test_screenshot_rejects_invalid_image_data(client, monkeypatch, data, message):
    import electron_playwright_mcp.server as server

    real_client = httpx.AsyncClient
    monkeypatch.setattr(server.httpx, "AsyncClient", lambda **kwargs: real_client(
        **kwargs, transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"data": data}))
    ))
    with pytest.raises(ToolError, match=message):
        await client.call_tool("playwright_browser_take_screenshot", {})


async def test_all_tool_names_fit_provider_limits_with_browser_prefixes(client: Client) -> None:
    # Strands prefixes MCP tools with the server name (`user_browser_` / `cloud_browser_`);
    # OpenAI-compatible providers reject function names longer than 64 characters.
    longest_prefix = "cloud_browser_"
    too_long = sorted(
        f"{longest_prefix}{tool.name}" for tool in await client.list_tools()
        if len(f"{longest_prefix}{tool.name}") > 64
    )
    assert too_long == []


async def test_run_script_result_is_any_json_value(client: Client) -> None:
    # The host returns whatever the script returns; a typed result fails FastMCP output validation.
    tools = {tool.name: tool for tool in await client.list_tools()}
    result = tools["playwright_Run_JavaScript_in_the_current_tab"].outputSchema["properties"]["result"]
    assert "type" not in result


async def test_screenshot_surfaces_host_error_message(client: Client, monkeypatch) -> None:
    from electron_playwright_mcp import server
    real_client = httpx.AsyncClient
    body = {"error": "Active tab t1 (ron://home) has no visible page surface: it is an internal Ron page. Navigate this tab to a website first."}
    monkeypatch.setattr(server.httpx, "AsyncClient", lambda **kwargs: real_client(
        **kwargs, transport=httpx.MockTransport(lambda _request: httpx.Response(400, json=body))))
    with pytest.raises(ToolError, match="no visible page surface"):
        await client.call_tool("playwright_browser_take_screenshot", {})


async def test_screenshot_maps_transport_timeout(client: Client, monkeypatch) -> None:
    from electron_playwright_mcp import server
    real_client = httpx.AsyncClient

    def timeout(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("read timed out")

    monkeypatch.setattr(server.httpx, "AsyncClient", lambda **kwargs: real_client(
        **kwargs, transport=httpx.MockTransport(timeout)))
    with pytest.raises(ToolError, match="timed out"):
        await client.call_tool("playwright_browser_take_screenshot", {})


async def test_manage_tabs_exposes_split_and_unsplit_actions_without_row_stacking(client: Client) -> None:
    tools = {tool.name: tool for tool in await client.list_tools()}
    manage = tools["playwright_Manage_tabs"]
    props = manage.inputSchema["properties"]
    assert set(props["action"]["enum"]) == {"list", "new", "close", "select", "split", "unsplit"}
    assert set(props["layout"]["enum"]) == {"50-50", "2x1-left", "2x1-right", "2x2"}
    assert set(props["position"]["enum"]) == {
        "left",
        "right",
        "top-left",
        "bottom-left",
        "top-right",
        "bottom-right",
    }
    assert "1x2" not in props["layout"]["enum"]
    assert "top" not in props["position"]["enum"]

    list_tabs = tools["playwright_List_tabs"]
    out_props = list_tabs.outputSchema["properties"]
    assert "tabs" in out_props
    assert "split" in out_props


async def test_manage_tabs_split_and_unsplit_forward_payloads(monkeypatch) -> None:
    from electron_playwright_mcp import server

    seen: list[dict] = []
    real_client = httpx.AsyncClient

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else {}
        seen.append({"method": request.method, "path": request.url.path, "body": body})
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "tabs": [{"id": "t1", "index": 0, "url": "https://a.com", "title": "A", "active": True, "inSplit": True, "pane": "left"}],
                    "split": {"mode": "split-2", "panes": {"left": "t1", "right": "t2"}},
                },
            )
        return httpx.Response(
            200,
            json={
                "status": body.get("action"),
                "split": {"mode": "single" if body.get("action") == "unsplit" else "split-2", "panes": {}},
                "tabs": [],
            },
        )

    monkeypatch.setattr(
        server.httpx,
        "AsyncClient",
        lambda **kwargs: real_client(**kwargs, transport=httpx.MockTransport(respond)),
    )

    async def approve(message, response_type, params, context):
        return ElicitResult(action="accept")

    async with Client(server.create_mcp(), elicitation_handler=approve) as fastmcp_client:
        await fastmcp_client.call_tool(
            "playwright_Manage_tabs",
            {"action": "split", "layout": "50-50", "tabIds": ["t1", "t2"]},
        )
        await fastmcp_client.call_tool(
            "playwright_Manage_tabs",
            {"action": "unsplit", "all": True},
        )
        listed = await fastmcp_client.call_tool("playwright_List_tabs", {})

    assert seen[0]["body"] == {"action": "split", "layout": "50-50", "tabIds": ["t1", "t2"]}
    assert seen[1]["body"] == {"action": "unsplit", "all": True}
    assert json.loads(listed.content[0].text)["split"]["mode"] == "split-2"
