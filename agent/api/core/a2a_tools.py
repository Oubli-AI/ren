"""Native A2A client tool for external A2A agents only.

Intra-process agents and specialists run directly in-process (e.g. ``call_specialist``);
this module strictly exposes external URLs configured in ``RON_A2A_AGENTS`` (excluding
any loopback URL matching ``panel_a2a_url()``).
"""

from __future__ import annotations

import logging
import os
from collections.abc import Sequence
from typing import Any, Final
from urllib.parse import urlsplit

from strands.types.tools import AgentTool
from strands.vended_tools import make_a2a_client

logger = logging.getLogger(__name__)

A2A_TOOL_NAMES = ("a2a_client",)
RESEARCH_SPECIALIST_ID: Final[str] = "00000000-0000-4000-8000-000000007273"


def a2a_enabled() -> bool:
    """A2A is on by default; ``PANEL_A2A_ENABLED=0`` turns external A2A client tools off."""
    return os.getenv("PANEL_A2A_ENABLED", "1").strip().lower() not in {"0", "false", "no", ""}


def panel_a2a_url() -> str:
    """Historical/configured Ron A2A URL prefix (excluded from outbound ``a2a_agent_urls``)."""
    from agent.api.core import config

    return os.getenv("PANEL_A2A_URL", f"http://127.0.0.1:{config.API_PORT}/a2a").rstrip("/")


def _valid(url: str) -> bool:
    parsed = urlsplit(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc) and not parsed.query and not parsed.fragment


def _is_local_loopback_panel_url(url: str, panel_base: str) -> bool:
    if url == panel_base or url.startswith(panel_base + "/"):
        return True
    parsed = urlsplit(url)
    base = urlsplit(panel_base)
    host = (parsed.hostname or "").lower()
    if host in {"127.0.0.1", "localhost", "::1"} and parsed.port == base.port and (
        parsed.path == base.path or parsed.path.startswith(base.path.rstrip("/") + "/")
    ):
        return True
    return False


def a2a_agent_urls(extra: Sequence[str] | None = None) -> list[str]:
    """Strictly external A2A endpoints from ``RON_A2A_AGENTS`` (and ``extra``), excluding ``panel_a2a_url()``."""
    if not a2a_enabled():
        return []
    panel_base = panel_a2a_url()
    urls: list[str] = []
    configured = os.getenv("RON_A2A_AGENTS", "")
    for raw in [*configured.split(","), *(extra or [])]:
        url = raw.strip().rstrip("/")
        if not url or not _valid(url) or _is_local_loopback_panel_url(url, panel_base):
            continue
        if url not in urls:
            urls.append(url)
    return urls


def a2a_tools(*, extra_agents: Sequence[str] | None = None) -> list[AgentTool]:
    """Strands' native ``make_a2a_client`` tool for external peers, or ``[]`` when none are configured."""
    urls = a2a_agent_urls(extra_agents)
    if not urls:
        return []
    return [make_a2a_client(allowed_endpoints=urls)]


def is_a2a_tool(name: str) -> bool:
    return name in A2A_TOOL_NAMES


def a2a_tool_names(tools: Sequence[Any]) -> list[str]:
    return [tool.tool_name for tool in tools if is_a2a_tool(getattr(tool, "tool_name", ""))]


__all__ = [
    "A2A_TOOL_NAMES",
    "RESEARCH_SPECIALIST_ID",
    "a2a_agent_urls",
    "a2a_enabled",
    "a2a_tool_names",
    "a2a_tools",
    "is_a2a_tool",
    "panel_a2a_url",
]
