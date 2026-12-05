"""A hosted MCP server's tools through one process-wide Strands ``MCPClient`` (Streamable HTTP, a bearer token or an\n``httpx.Auth`` such as FastMCP's ``OAuth``).

The client starts on first use and stays open for the process, so every agent built from it shares one session. A server
that can't be reached is left out of that agent and tried again for the next.
"""

from __future__ import annotations

import logging
import threading

import httpx

from strands.tools.mcp import MCPClient, ToolFilters
from strands.tools.mcp.mcp_agent_tool import MCPAgentTool
from strands.tools.mcp.mcp_tasks import DEFAULT_TASK_CONFIG, DEFAULT_TASK_REQUEST_TIMEOUT
from strands.types.tools import AgentTool

logger = logging.getLogger(__name__)


class HostedMCP:
    """The tools of the MCP server at ``url``, prefixed ``<prefix>_`` (unprefixed when ``prefix`` is None).

    ``tool_filters`` is the native ``MCPClient`` filter (matched against the server's own tool names): a server whose
    full tool list is too large to send on every model call lists only the tools it names.
    """

    def __init__(self, prefix: str | None, *, tool_filters: ToolFilters | None = None) -> None:
        self.prefix = prefix
        self._tool_filters = tool_filters
        self._lock = threading.Lock()
        self._client: MCPClient | None = None
        self._tools: list[AgentTool] = []

    def tools(self, url: str, token: str | None = None, auth: httpx.Auth | None = None) -> list[AgentTool]:
        with self._lock:
            # A server that listed no tools is asked again: a hub lists a side's tools only while it is attached.
            if self._client is not None and (not self._client._is_session_active() or not self._tools):
                self._client.stop(None, None, None)
                self._client = None
                self._tools = []
            if self._client is None:
                client = MCPClient(
                    url=url,
                    headers={"Authorization": f"Bearer {token}"} if token else None,
                    auth_provider=auth,
                    prefix=self.prefix,
                    tool_filters=self._tool_filters,
                    tasks_config=DEFAULT_TASK_CONFIG,
                )
                try:
                    client.start()
                    loaded = list(client.list_tools_sync())
                    for item in loaded:
                        if (
                            isinstance(item, MCPAgentTool)
                            and item.timeout is None
                            and not client._should_use_task(item.mcp_tool.name)
                        ):
                            item.timeout = DEFAULT_TASK_REQUEST_TIMEOUT
                    self._tools = loaded
                except Exception:
                    logger.exception("The %s MCP server didn't start; its tools are left out", self.prefix or url)
                    client.stop(None, None, None)
                    return []
                self._client = client
            return list(self._tools)
