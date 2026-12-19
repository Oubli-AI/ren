"""Native MCP Apps host bridge for Oubli.

Connects to configured MCP App servers (such as OubliTelnyxMCP, and optional
``strands-tools`` when ``RON_STRANDS_TOOLS_MCP_URL`` is set) using native
Strands ``MCPClient`` instances with ``tool_filters`` for model-visible tools
and native ``fastmcp.Client`` for ``ui://`` resource reads and iframe tool calls.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, cast
from weakref import WeakKeyDictionary

from fastmcp import Client as FastMCPClient
from fastmcp.apps.config import UI_MIME_TYPE
from fastmcp.client.transports import StreamableHttpTransport
from strands.tools.mcp import MCPClient, ToolFilters
from strands.tools.mcp.mcp_agent_tool import MCPAgentTool

from agent.api.core import config as app_config

logger = logging.getLogger(__name__)

MCP_APP_MIME_TYPE = UI_MIME_TYPE
STRANDS_TOOLS_SERVER_ID = "strands-tools"
STRANDS_TOOLS_PREFIX = "strands"
TELNYX_SERVER_ID = "telnyx"
TELNYX_PREFIX = "telnyx"
PREFAB_GENERATIVE_URI = "ui://prefab/generative.html"


class McpAppError(RuntimeError):
    """Raised when an MCP App resource or tool call cannot be satisfied."""

    def __init__(self, message: str, *, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class McpAppServerConfig:
    server_id: str
    url: str
    prefix: str
    token: str = ""

    def headers(self) -> dict[str, str] | None:
        raw = self.token.strip()
        if not raw:
            return None
        auth = raw if raw.lower().startswith("bearer ") else f"Bearer {raw}"
        return {"Authorization": auth}


@dataclass(frozen=True)
class McpAppToolBinding:
    server: str
    tool_name: str
    resource_uri: str


def _as_str_mapping(value: object) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    raw = cast(Mapping[object, Any], value)
    return {str(k): v for k, v in raw.items()}


def _ui_meta(meta: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if meta is None:
        return None
    return _as_str_mapping(meta.get("ui"))


def tool_ui_resource_uri(meta: Mapping[str, Any] | None) -> str | None:
    """Return the MCP Apps ``ui://`` resource URI declared on a tool's ``_meta``."""
    ui = _ui_meta(meta)
    if ui is not None:
        uri = ui.get("resourceUri")
        if isinstance(uri, str) and uri.startswith("ui://"):
            return uri
    if meta is not None:
        legacy = meta.get("ui/resourceUri")
        if isinstance(legacy, str) and legacy.startswith("ui://"):
            return legacy
    return None


def is_tool_visibility_app_only(meta: Mapping[str, Any] | None) -> bool:
    """True when ``_meta.ui.visibility`` restricts the tool to the iframe app only."""
    ui = _ui_meta(meta)
    if ui is None:
        return False
    visibility = ui.get("visibility")
    if not isinstance(visibility, list):
        return False
    return "app" in visibility and "model" not in visibility


def _extract_resource_ui_meta(item: object) -> dict[str, Any] | None:
    for attr in ("meta", "_meta"):
        ui = _ui_meta(_as_str_mapping(getattr(item, attr, None)))
        if ui is not None:
            return ui
    as_map = _as_str_mapping(item)
    if as_map is not None:
        for key in ("_meta", "meta"):
            ui = _ui_meta(_as_str_mapping(as_map.get(key)))
            if ui is not None:
                return ui
    return None


class McpAppRegistry:
    """Registry for MCP App servers, ``ui://`` tool bindings, and native host proxy calls."""

    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.Lock()
        self._bindings: dict[str, McpAppToolBinding] = {}
        self._extra_servers: dict[str, McpAppServerConfig] = {}
        self._pooled_clients: WeakKeyDictionary[
            asyncio.AbstractEventLoop, dict[str, tuple[McpAppServerConfig, FastMCPClient[StreamableHttpTransport]]]
        ] = WeakKeyDictionary()
        self._client_locks: WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = WeakKeyDictionary()
        self._retired_clients: WeakKeyDictionary[
            asyncio.AbstractEventLoop, list[FastMCPClient[StreamableHttpTransport]]
        ] = WeakKeyDictionary()

    def register_server(self, cfg: McpAppServerConfig) -> None:
        with self._lock:
            self._extra_servers[cfg.server_id] = cfg
            for loop, entries in list(self._pooled_clients.items()):
                removed = entries.pop(cfg.server_id, None)
                if removed is not None:
                    self._retired_clients.setdefault(loop, []).append(removed[1])
        from agent.api.core.provider_clients import evict_mcp_clients

        evict_mcp_clients(lambda key: len(key) >= 3 and key[0] == "mcp_app" and key[1] == id(self) and key[2] == cfg.server_id)

    def register_tool_binding(self, registered_name: str, binding: McpAppToolBinding) -> None:
        with self._lock:
            self._bindings[registered_name] = binding

    def _server_configs(self) -> dict[str, McpAppServerConfig]:
        servers: dict[str, McpAppServerConfig] = {}
        if app_config.TELNYX_MCP_URL and app_config.TELNYX_MCP_AUTHORIZATION:
            servers[TELNYX_SERVER_ID] = McpAppServerConfig(
                server_id=TELNYX_SERVER_ID,
                url=app_config.TELNYX_MCP_URL,
                prefix=TELNYX_PREFIX,
                token=app_config.TELNYX_MCP_AUTHORIZATION,
            )
        if app_config.STRANDS_TOOLS_MCP_URL:
            servers[STRANDS_TOOLS_SERVER_ID] = McpAppServerConfig(
                server_id=STRANDS_TOOLS_SERVER_ID,
                url=app_config.STRANDS_TOOLS_MCP_URL,
                prefix=STRANDS_TOOLS_PREFIX,
                token=app_config.STRANDS_TOOLS_MCP_TOKEN,
            )
        with self._lock:
            servers.update(self._extra_servers)
        return servers

    def get_server(self, server_id: str) -> McpAppServerConfig | None:
        return self._server_configs().get(server_id)

    def filter_tool(self, server_id: str) -> Callable[[MCPAgentTool], bool]:
        """Native Strands ``tool_filters['rejected']`` callback: records ``ui://`` bindings and hides app-only tools."""
        def reject(tool_obj: MCPAgentTool) -> bool:
            meta = _as_str_mapping(getattr(tool_obj.mcp_tool, "meta", None))
            uri = tool_ui_resource_uri(meta)
            if uri is not None:
                raw_name = tool_obj.mcp_tool.name
                binding = McpAppToolBinding(server=server_id, tool_name=raw_name, resource_uri=uri)
                with self._lock:
                    self._bindings[tool_obj.tool_name] = binding
                    self._bindings[raw_name] = binding
            return is_tool_visibility_app_only(meta)

        return reject

    def clients(self) -> list[MCPClient]:
        """Lifespan-owned native Strands ``MCPClient`` instances for every configured MCP App server."""
        from agent.api.core.provider_clients import get_mcp_client

        result: list[MCPClient] = []
        for cfg in self._server_configs().values():
            key = ("mcp_app", id(self), cfg.server_id, cfg.url, cfg.prefix, cfg.token)
            result.append(
                get_mcp_client(
                    key,
                    lambda cfg=cfg: MCPClient(
                        url=cfg.url,
                        headers=cfg.headers(),
                        prefix=cfg.prefix,
                        continue_on_error=True,
                        auto_reconnect=True,
                        tool_filters=cast(ToolFilters, {"rejected": [self.filter_tool(cfg.server_id)]}),
                    ),
                )
            )
        return result

    def describe_tool_app(
        self,
        tool_name: str | None,
        structured_content: Any = None,
    ) -> dict[str, str] | None:
        """Resolve ``{server, toolName, resourceUri}`` for a finished tool call, or ``None``."""
        if tool_name:
            with self._lock:
                binding = self._bindings.get(tool_name)
            if binding is not None:
                return {
                    "server": binding.server,
                    "toolName": binding.tool_name,
                    "resourceUri": binding.resource_uri,
                }
        structured_map = _as_str_mapping(structured_content)
        if structured_map is not None and "$prefab" in structured_map:
            configs = self._server_configs()
            chosen: McpAppServerConfig | None = None
            if tool_name:
                for cfg in configs.values():
                    if tool_name.startswith(f"{cfg.prefix}_"):
                        chosen = cfg
                        break
            if chosen is None and configs:
                chosen = next(iter(configs.values()))
            if chosen is not None:
                raw_name = (tool_name or "generate_prefab_ui").removeprefix(f"{chosen.prefix}_")
                return {
                    "server": chosen.server_id,
                    "toolName": raw_name,
                    "resourceUri": PREFAB_GENERATIVE_URI,
                }
        return None

    def status(self) -> dict[str, Any]:
        configs = self._server_configs()
        with self._lock:
            bindings = {
                name: {
                    "server": b.server,
                    "toolName": b.tool_name,
                    "resourceUri": b.resource_uri,
                }
                for name, b in sorted(self._bindings.items())
            }
        return {
            "servers": {
                sid: {"url": cfg.url, "prefix": cfg.prefix}
                for sid, cfg in sorted(configs.items())
            },
            "tools": bindings,
        }

    def _fastmcp_client(self, cfg: McpAppServerConfig) -> FastMCPClient[StreamableHttpTransport]:
        transport = StreamableHttpTransport(cfg.url, headers=cfg.headers())
        return FastMCPClient(transport, timeout=None)

    def _loop_lock(self, loop: asyncio.AbstractEventLoop) -> asyncio.Lock:
        with self._lock:
            lock = self._client_locks.get(loop)
            if lock is None:
                lock = asyncio.Lock()
                self._client_locks[loop] = lock
            return lock

    async def _drain_retired(self, loop: asyncio.AbstractEventLoop) -> None:
        with self._lock:
            retired = self._retired_clients.pop(loop, [])
        for old in retired:
            try:
                await old.__aexit__(None, None, None)
            except Exception:
                logger.debug("Retired MCP App client close failed", exc_info=True)

    async def _acquire_fastmcp_client(self, cfg: McpAppServerConfig) -> FastMCPClient[StreamableHttpTransport]:
        loop = asyncio.get_running_loop()
        await self._drain_retired(loop)
        async with self._loop_lock(loop):
            with self._lock:
                entries = self._pooled_clients.setdefault(loop, {})
                existing = entries.get(cfg.server_id)
            if existing is not None:
                existing_cfg, existing_client = existing
                if existing_cfg == cfg and existing_client.is_connected():
                    return existing_client
                with self._lock:
                    if self._pooled_clients.get(loop, {}).get(cfg.server_id) is existing:
                        entries.pop(cfg.server_id, None)
                try:
                    await existing_client.__aexit__(None, None, None)
                except Exception:
                    logger.debug("Stale MCP App client close failed", exc_info=True)
            client = self._fastmcp_client(cfg)
            await client.__aenter__()
            with self._lock:
                self._pooled_clients.setdefault(loop, {})[cfg.server_id] = (cfg, client)
            return client

    async def _drop_fastmcp_client(
        self,
        cfg: McpAppServerConfig,
        client: FastMCPClient[StreamableHttpTransport],
    ) -> None:
        loop = asyncio.get_running_loop()
        with self._lock:
            entries = self._pooled_clients.get(loop)
            if entries is not None:
                current = entries.get(cfg.server_id)
                if current is not None and current[1] is client:
                    entries.pop(cfg.server_id, None)
        try:
            await client.__aexit__(None, None, None)
        except Exception:
            logger.debug("Errored MCP App client close failed", exc_info=True)

    async def aclose(self) -> None:
        """Close pooled ``fastmcp.Client`` sessions on the current event loop."""
        loop = asyncio.get_running_loop()
        await self._drain_retired(loop)
        async with self._loop_lock(loop):
            with self._lock:
                entries = self._pooled_clients.pop(loop, {})
            for _, client in entries.values():
                try:
                    await client.__aexit__(None, None, None)
                except Exception:
                    logger.debug("MCP App client close failed", exc_info=True)

    async def read_resource(self, server_id: str, uri: str) -> dict[str, Any]:
        """Read an MCP App ``ui://`` resource via native ``fastmcp.Client.read_resource_mcp``."""
        if not uri.startswith("ui://"):
            raise McpAppError("Only ui:// MCP App resources may be read through this endpoint", status_code=400)
        cfg = self.get_server(server_id)
        if cfg is None:
            raise McpAppError(f"Unknown MCP App server: {server_id}", status_code=404)
        client: FastMCPClient[StreamableHttpTransport] | None = None
        try:
            client = await self._acquire_fastmcp_client(cfg)
            result = await client.read_resource_mcp(uri)
            if not result.contents:
                raise McpAppError(f"Resource not found: {uri}", status_code=404)
            item = result.contents[0]
            mime_type = getattr(item, "mimeType", None) or ""
            if not mime_type.startswith(MCP_APP_MIME_TYPE):
                raise McpAppError(f"Unsupported MCP App MIME type: {mime_type!r}", status_code=415)
            text = getattr(item, "text", None)
            blob = getattr(item, "blob", None)
            if isinstance(text, str):
                html = text
            elif isinstance(blob, str):
                html = base64.b64decode(blob).decode("utf-8")
            else:
                raise McpAppError(f"Resource {uri} returned neither text nor blob HTML", status_code=502)

            ui_meta = _extract_resource_ui_meta(item)
            csp = _as_str_mapping(ui_meta.get("csp")) if ui_meta else None
            permissions = _as_str_mapping(ui_meta.get("permissions")) if ui_meta else None
            if csp is None or permissions is None:
                listing = await client.list_resources_mcp()
                for listed in listing.resources:
                    if str(listed.uri) == uri:
                        listed_ui = _extract_resource_ui_meta(listed)
                        if listed_ui is not None:
                            if csp is None:
                                csp = _as_str_mapping(listed_ui.get("csp"))
                            if permissions is None:
                                permissions = _as_str_mapping(listed_ui.get("permissions"))
                        break
            return {
                "uri": uri,
                "mimeType": mime_type,
                "html": html,
                "csp": csp,
                "permissions": permissions,
            }
        except McpAppError:
            raise
        except Exception as exc:
            if client is not None:
                await self._drop_fastmcp_client(cfg, client)
            logger.exception("Failed to read MCP App resource %s from %s", uri, server_id)
            raise McpAppError(f"Failed to read MCP App resource {uri}: {exc}", status_code=502) from exc

    async def call_tool(self, server_id: str, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Proxy an iframe ``AppBridge.oncalltool`` invocation via native ``fastmcp.Client.call_tool_mcp``."""
        if not name or not name.strip():
            raise McpAppError("Tool name is required", status_code=400)
        cfg = self.get_server(server_id)
        if cfg is None:
            raise McpAppError(f"Unknown MCP App server: {server_id}", status_code=404)
        client: FastMCPClient[StreamableHttpTransport] | None = None
        try:
            client = await self._acquire_fastmcp_client(cfg)
            result = await client.call_tool_mcp(name, arguments or {})
            return result.model_dump(mode="json", by_alias=True, exclude_none=True)
        except McpAppError:
            raise
        except Exception as exc:
            if client is not None:
                await self._drop_fastmcp_client(cfg, client)
            logger.exception("Failed to call MCP App tool %s on %s", name, server_id)
            raise McpAppError(f"Failed to call MCP App tool {name}: {exc}", status_code=502) from exc

    def directive(self) -> str:
        """System-prompt instructions for connected MCP App servers (OubliTelnyxMCP)."""
        if self.get_server(TELNYX_SERVER_ID) is None:
            return ""
        number = app_config.TELNYX_FROM_NUMBER
        texml_app = app_config.TELNYX_TEXML_APP_ID
        return (
            "\n\n## Oubli's Telnyx line (OubliTelnyxMCP — `telnyx_*`)\n"
            f"Oubli's phone number is `{number}` (TeXML app `{texml_app}`). "
            "Use the connected `telnyx_*` tools (CodeMode `telnyx_search`/`telnyx_get_schema`/`telnyx_execute` and its "
            "interactive FastMCP Apps) for SMS, MMS, and voice calls on Oubli's line:\n"
            f"- **Send SMS or MMS**: call Telnyx `POST /v2/messages` via `telnyx_execute` (or the messaging app) with "
            f"`from: \"{number}\"`, `to: \"+1...\"`, `text`, and `media_urls` (for MMS).\n"
            "- **Read inbound SMS/MMS**: use `phone_number_texts` from the hub (after loading `phone`), which stores "
            "every incoming text and MMS media URL delivered to Oubli's number.\n"
            f"- **Place an outgoing voice call (Oubli speaks live via Gemini Live)**: call Telnyx "
            f"`POST /v2/texml/calls/{texml_app}` via `telnyx_execute` with `From: \"{number}\"`, `To: \"+1...\"`, "
            "and pass `Url` pointing to Oubli's `/gemini/answer` endpoint with `direction=outbound`, `purpose=...`, "
            "and `context=...` (or omit `Url` to use the TeXML app's configured Gemini Live voice URL). "
            "Incoming calls to Oubli's number are already answered live by Oubli on `/gemini/answer`."
        )


_registry = McpAppRegistry()


def get_mcp_app_registry() -> McpAppRegistry:
    return _registry


def mcp_app_clients() -> list[MCPClient]:
    return _registry.clients()


def mcp_apps_directive() -> str:
    return _registry.directive()


async def close_mcp_app_clients() -> None:
    await _registry.aclose()


def describe_tool_app(tool_name: str | None, structured_content: Any = None) -> dict[str, str] | None:
    return _registry.describe_tool_app(tool_name, structured_content)


def enrich_snapshot_messages(messages: list[Any]) -> list[Any]:
    """Attach ``mcpApp`` descriptors to ``toolResult`` blocks using copy-on-write without mutating originals."""
    tool_names: dict[str, str] = {}
    for raw_msg in messages:
        msg = _as_str_mapping(raw_msg)
        if msg is None:
            continue
        raw_content = msg.get("content")
        if not isinstance(raw_content, list):
            continue
        for raw_block in cast(list[object], raw_content):
            block = _as_str_mapping(raw_block)
            if block is None:
                continue
            tu = _as_str_mapping(block.get("toolUse"))
            if tu is None:
                continue
            tid = tu.get("toolUseId")
            tname = tu.get("name")
            if isinstance(tid, str) and isinstance(tname, str):
                tool_names[tid] = tname

    result_messages: list[Any] = []
    changed_any = False
    for raw_msg in messages:
        if not isinstance(raw_msg, dict):
            result_messages.append(raw_msg)
            continue
        msg_dict = cast(dict[str, Any], raw_msg)
        raw_content = msg_dict.get("content")
        if not isinstance(raw_content, list):
            result_messages.append(raw_msg)
            continue
        content_list = cast(list[object], raw_content)
        new_content: list[Any] | None = None
        for idx, raw_block in enumerate(content_list):
            if not isinstance(raw_block, dict):
                if new_content is not None:
                    new_content.append(raw_block)
                continue
            block_dict = cast(dict[str, Any], raw_block)
            raw_tr = block_dict.get("toolResult")
            if not isinstance(raw_tr, dict):
                if new_content is not None:
                    new_content.append(raw_block)
                continue
            tr = cast(dict[str, Any], raw_tr)
            tid = tr.get("toolUseId")
            tname = tool_names.get(tid) if isinstance(tid, str) else None
            app_desc = describe_tool_app(tname, tr.get("structuredContent"))
            if app_desc is not None:
                if new_content is None:
                    new_content = list(content_list[:idx])
                new_content.append({**block_dict, "toolResult": {**tr, "mcpApp": app_desc}})
            elif new_content is not None:
                new_content.append(raw_block)
        if new_content is not None:
            changed_any = True
            result_messages.append({**msg_dict, "content": new_content})
        else:
            result_messages.append(raw_msg)
    return result_messages if changed_any else list(messages)
