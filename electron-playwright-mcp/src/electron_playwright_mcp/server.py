from __future__ import annotations

import argparse
import asyncio
import os
import base64
import json
from dataclasses import dataclass
from importlib.resources import files
from typing import Any
from weakref import WeakKeyDictionary

import httpx
import yaml
from fastmcp import FastMCP
from fastmcp.apps.approval import Approval
from fastmcp.exceptions import ToolError
from fastmcp.server.elicitation import AcceptedElicitation
from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.server.providers.openapi import MCPType, RouteMap
from fastmcp.tools.tool import ToolResult
from mcp.types import ImageContent, TextContent


@dataclass(frozen=True)
class OpenAPISurface:
    namespace: str
    name: str
    spec_file: str
    base_url_env: str


SURFACES = (
    OpenAPISurface(
        namespace="cdp",
        name="Chrome DevTools Protocol",
        spec_file="cdp_openapi.yaml",
        base_url_env="ELECTRON_PLAYWRIGHT_MCP_CDP_URL",
    ),
    OpenAPISurface(
        namespace="electron",
        name="Electron Remote Control",
        spec_file="electron_openapi.yaml",
        base_url_env="ELECTRON_PLAYWRIGHT_MCP_ELECTRON_URL",
    ),
    OpenAPISurface(
        namespace="playwright",
        name="Playwright Automation",
        spec_file="playwright_openapi.yaml",
        base_url_env="ELECTRON_PLAYWRIGHT_MCP_PLAYWRIGHT_URL",
    ),
)

OPENAPI_ROUTE_MAPS = [
    RouteMap(pattern=r"^/screenshot$", mcp_type=MCPType.EXCLUDE),
    # Chromium debugger HTTP and detached BrowserWindow loaders are not the
    # host tab bar. First match wins; these must stay above the catch-alls.
    RouteMap(pattern=r"^/json$", mcp_type=MCPType.EXCLUDE),
    RouteMap(pattern=r"^/json/list$", mcp_type=MCPType.EXCLUDE),
    RouteMap(pattern=r"^/json/new$", mcp_type=MCPType.EXCLUDE),
    RouteMap(pattern=r"^/json/activate(?:/.*)?$", mcp_type=MCPType.EXCLUDE),
    RouteMap(pattern=r"^/json/close(?:/.*)?$", mcp_type=MCPType.EXCLUDE),
    RouteMap(pattern=r"^/window/create$", mcp_type=MCPType.EXCLUDE),
    RouteMap(pattern=r"^/window/\{id\}/loadURL$", mcp_type=MCPType.EXCLUDE),
    RouteMap(pattern=r"^/window/\{id\}/loadFile$", mcp_type=MCPType.EXCLUDE),
    RouteMap(
        methods=["GET"],
        pattern=r".*",
        mcp_type=MCPType.TOOL,
        mcp_tags={"read", "safe"},
    ),
    RouteMap(
        methods=["POST", "PUT", "PATCH", "DELETE"],
        pattern=r".*",
        mcp_type=MCPType.TOOL,
        mcp_tags={"mutation", "approval-required"},
    ),
]


class ApprovalRequiredMiddleware(Middleware):
    """Enforce user consent for OpenAPI routes tagged as mutating."""

    async def on_call_tool(self, context: MiddlewareContext, call_next):
        tool_name = context.message.name
        fastmcp_context = context.fastmcp_context
        if fastmcp_context is None:
            raise ToolError("FastMCP context is required for approval enforcement.")

        tool = await fastmcp_context.fastmcp.get_tool(tool_name)
        if tool and "approval-required" in tool.tags:
            result = await fastmcp_context.elicit(
                message=f"Approve browser automation action: {tool_name}",
                response_type=None,
            )
            if not isinstance(result, AcceptedElicitation):
                raise ToolError(f"Browser automation action rejected: {tool_name}")

        return await call_next(context)


def create_mcp(
    *,
    cdp_url: str | None = None,
    electron_url: str | None = None,
    playwright_url: str | None = None,
    require_approval: bool | None = None,
) -> FastMCP:
    if require_approval is None:
        require_approval = os.getenv("ELECTRON_PLAYWRIGHT_MCP_REQUIRE_APPROVAL", "true").strip().lower() not in (
            "0",
            "false",
            "no",
            "off",
        )
    middleware = [ApprovalRequiredMiddleware()] if require_approval else []
    server = FastMCP("electron-playwright-mcp", middleware=middleware)
    if require_approval:
        server.add_provider(Approval(title="Browser Automation Approval Required"))

    explicit_urls: dict[str, str | None] = {
        "cdp": cdp_url,
        "electron": electron_url,
        "playwright": playwright_url,
    }
    for surface in SURFACES:
        server.mount(_openapi_server(surface, explicit_url=explicit_urls[surface.namespace]), namespace=surface.namespace)

    playwright_surface = SURFACES[2]
    resolved_playwright_url = _resolve_url(
        playwright_surface,
        _load_openapi_spec(playwright_surface.spec_file),
        playwright_url,
    )
    screenshot_clients: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = WeakKeyDictionary()
    fallback_screenshot_client: httpx.AsyncClient | None = None

    def _screenshot_client() -> httpx.AsyncClient:
        nonlocal fallback_screenshot_client
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            if fallback_screenshot_client is None or fallback_screenshot_client.is_closed:
                fallback_screenshot_client = httpx.AsyncClient(base_url=resolved_playwright_url, timeout=30.0)
            return fallback_screenshot_client
        client = screenshot_clients.get(loop)
        if client is None or client.is_closed:
            client = httpx.AsyncClient(base_url=resolved_playwright_url, timeout=30.0)
            screenshot_clients[loop] = client
        return client

    # Official Playwright MCP name. Prefixed server names (`cloud_browser_playwright_…`)
    # must stay ≤ 64 chars: OpenAI-compatible providers reject longer function names.
    @server.tool(name="playwright_browser_take_screenshot",
                 tags={"playwright", "read", "safe"})
    async def screenshot(
        ref: str | None = None,
        full_page: bool = False,
        format: str = "png",
        quality: int | None = None,
    ) -> ToolResult:
        """See the active tab's viewport (or a snapshot ref / full page) as an actual image.

        Returns PNG (or JPEG/WebP when asked) image content plus URL/tab metadata, never base64 text.
        Use after navigation or when a click is obscured to verify the visible UI.
        """
        fmt = format if format in ("png", "jpeg", "webp") else "png"
        mime = f"image/{fmt}"
        client = _screenshot_client()
        try:
            response = await client.post(
                "/screenshot",
                json={
                    "ref": ref,
                    "fullPage": full_page,
                    "format": fmt,
                    **({} if quality is None else {"quality": quality}),
                    "includeBase64": True,
                },
            )
        except httpx.TimeoutException as error:
            raise ToolError("Browser screenshot timed out after 30s; navigate the tab to a website and retry, do not reconnect.") from error
        if response.is_error:
            try:
                detail = response.json().get("error")
            except ValueError:
                detail = None
            raise ToolError(f"Browser screenshot failed ({response.status_code}): {detail or response.text[:200]}")
        payload = response.json()
        data = payload.pop("data", None)
        if not data:
            raise ToolError("Browser returned no screenshot image; update/restart the Electron MCP runtime.")
        try:
            image = base64.b64decode(data, validate=True)
        except (ValueError, TypeError) as error:
            raise ToolError("Browser returned invalid screenshot data") from error
        valid = {
            "image/png": b"\x89PNG\r\n\x1a\n",
            "image/jpeg": b"\xff\xd8\xff",
            "image/webp": b"RIFF",
        }[mime]
        if not image.startswith(valid):
            raise ToolError(f"Browser returned invalid {mime} screenshot")
        return ToolResult(content=[TextContent(type="text", text=json.dumps(payload)),
                                   ImageContent(type="image", data=data, mimeType=mime)])

    return server


def _openapi_server(surface: OpenAPISurface, *, explicit_url: str | None = None) -> FastMCP:
    spec = _load_openapi_spec(surface.spec_file)
    client = httpx.AsyncClient(base_url=_resolve_url(surface, spec, explicit_url), timeout=30.0)
    return FastMCP.from_openapi(
        openapi_spec=spec,
        client=client,
        name=surface.name,
        route_maps=OPENAPI_ROUTE_MAPS,
        tags={surface.namespace},
    )


def _load_openapi_spec(filename: str) -> dict[str, Any]:
    spec_path = files("electron_playwright_mcp.specs").joinpath(filename)
    return yaml.safe_load(spec_path.read_text())


def _resolve_url(surface: OpenAPISurface, spec: dict[str, Any], explicit: str | None = None) -> str:
    configured = explicit or os.getenv(surface.base_url_env)
    if configured:
        return configured

    servers = spec.get("servers") or []
    if not servers:
        msg = f"{surface.spec_file} does not declare an OpenAPI server URL"
        raise ValueError(msg)

    return str(servers[0]["url"])


def _base_url(surface: OpenAPISurface, spec: dict[str, Any]) -> str:
    return _resolve_url(surface, spec)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="electron-playwright-mcp server")
    parser.add_argument(
        "--transport",
        choices=("stdio", "streamable-http"),
        default="stdio",
        help="MCP transport to serve (default: stdio)",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host for streamable-http transport")
    parser.add_argument("--port", type=int, default=8932, help="Port for streamable-http transport")
    args = parser.parse_args(argv)

    server = create_mcp()
    if args.transport == "streamable-http":
        server.run(transport="streamable-http", host=args.host, port=args.port)
    else:
        server.run(transport="stdio")


if __name__ == "__main__":
    main()
