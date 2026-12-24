"""Browser targets for the Agent Panel.

A chat picks exactly one browser up front:

* ``user``  – the user's own Ron window on this machine (3000/8931/9222).
* ``cloud`` – a separate Ron instance; it defaults to the same local ports, so point ``RON_CLOUD_BROWSER_*_URL``
  elsewhere to keep the two apart. On the server it is Oubli desktop's window on Oubli's own desktop, beside this backend.

Both are served by the same ``electron-playwright-mcp`` stdio server; only the
``ELECTRON_PLAYWRIGHT_MCP_*_URL`` environment differs. On the server (``RON_BROWSER_VIA_HUB=1``) the user's window is
on the user's computer (the cloud window stays here), so its server is the one Oubli desktop serves there on Oubli's hub (``agent/desktop_link.py``),
reached at the hub's ``/desktop/mcp`` with the same tool names. This module owns those
definitions so the prompt and the catalog staging agree.
It never starts a client and never reads ``.env`` itself (config.py loads it).
"""

from __future__ import annotations

import logging
import os
import re
import shutil
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Final, Literal


if TYPE_CHECKING:
    from strands.tools.mcp import MCPAgentTool, MCPClient
    from strands.tools.mcp.mcp_client import ToolFilters

BrowserName = Literal["user", "cloud"]
BROWSERS: Final[tuple[str, ...]] = ("user", "cloud")

REPO_ROOT: Final[Path] = Path(__file__).resolve().parents[3]
logger = logging.getLogger(__name__)


def resolve_electron_mcp_command() -> str:
    """Resolve ``electron-playwright-mcp``: project venv first when present, else PATH (e.g. Docker /usr/local/bin)."""
    venv_cmd = REPO_ROOT / "venv" / "bin" / "electron-playwright-mcp"
    if venv_cmd.is_file():
        return str(venv_cmd)
    return shutil.which("electron-playwright-mcp") or str(venv_cmd)


#: electron-playwright-mcp stdio entrypoint (project venv when present, else PATH).
ELECTRON_MCP_COMMAND: Final[str] = resolve_electron_mcp_command()

_SURFACES: Final[tuple[tuple[str, str], ...]] = (
    # (RON_<TARGET>_BROWSER_<SURFACE>_URL suffix, env name the MCP server reads)
    ("ELECTRON", "ELECTRON_PLAYWRIGHT_MCP_ELECTRON_URL"),
    ("PLAYWRIGHT", "ELECTRON_PLAYWRIGHT_MCP_PLAYWRIGHT_URL"),
    ("CDP", "ELECTRON_PLAYWRIGHT_MCP_CDP_URL"),
)

_DEFAULT_URLS: Final[dict[str, dict[str, str]]] = {
    "user": {
        "ELECTRON": "http://127.0.0.1:3000/electron",
        "PLAYWRIGHT": "http://127.0.0.1:8931/mcp",
        "CDP": "http://127.0.0.1:9222",
    },
    "cloud": {
        "ELECTRON": "http://127.0.0.1:3000/electron",
        "PLAYWRIGHT": "http://127.0.0.1:8931/mcp",
        "CDP": "http://127.0.0.1:9222",
    },
}


def _validate(browser: str) -> BrowserName:
    if browser == "user" or browser == "cloud":
        return browser
    raise ValueError(f"browser must be one of {BROWSERS!r}, got {browser!r}")


def server_name(browser: str) -> str:
    """MCP server name (and tool prefix) for a browser target, e.g. ``user_browser``."""
    return f"{_validate(browser)}_browser"


def _surface_url(browser: BrowserName, surface: str) -> str:
    override = os.environ.get(f"RON_{browser.upper()}_BROWSER_{surface}_URL")
    return override if override else _DEFAULT_URLS[browser][surface]


def browser_electron_url(browser: str) -> str:
    """The Electron HTTP surface URL for a target; probed by the availability hook."""
    return _surface_url(_validate(browser), "ELECTRON")


def _hub_browser(browser: BrowserName) -> tuple[str, dict[str, str]] | None:
    """The hub's ``/desktop/mcp`` (Oubli desktop's own tools, ``browser_*``) when this backend reaches the user's window
    through Oubli's hub; None otherwise, and always for the cloud window."""
    hub = (os.environ.get("REN_HUB_URL") or "").strip().rstrip("/")
    if browser != "user" or os.environ.get("RON_BROWSER_VIA_HUB") != "1" or not hub:
        return None
    return (re.sub(r"^ws", "http", hub, count=1) + "/desktop/mcp",
            {"Authorization": f"Bearer {os.environ.get('REN_HUB_TOKEN', '')}"})


def browser_server_config(browser: str) -> dict[str, dict[str, object]]:
    """Strands MCP server config holding ONLY the selected browser's server: stdio, or the hub's (see ``_hub_browser``)."""
    name = _validate(browser)
    hub = _hub_browser(name)
    if hub is not None:
        url, headers = hub
        return {server_name(name): {"url": url, "headers": headers, "prefix": name}}
    return {server_name(name): {"command": resolve_electron_mcp_command(), "args": [], "env": browser_stdio_env(name)}}


def browser_stdio_env(browser: str) -> dict[str, str]:
    """The stdio server's surface URLs for a target: the user's window on this machine."""
    name = _validate(browser)
    return {env_name: _surface_url(name, surface) for surface, env_name in _SURFACES}


def default_browser() -> str:
    """Browser used when a request omits ``browser``; ``RON_BROWSER_DEFAULT`` or ``user``."""
    return _validate(os.environ.get("RON_BROWSER_DEFAULT", "user"))


def is_browser_tool(name: str) -> bool:
    """``True`` for any tool staged from a browser server (``user_browser_*`` / ``cloud_browser_*``)."""
    return any(name.startswith(f"{server_name(browser)}_") for browser in BROWSERS)


def _tools_changed(previous: list[str], tools: list[MCPAgentTool]) -> None:
    logger.info("the user's window's tools changed: %d before, %d now", len(previous), len(tools))


def browser_client_factory(browser: str, *, tool_filters: ToolFilters | None = None,
                           extra_env: Mapping[str, str] | Callable[[], Mapping[str, str]] | None = None,
                           continue_on_error: bool = False) -> Callable[[], MCPClient]:
    """Factory for an UNSTARTED, prefixed ``MCPClient`` with the no-approval elicitation policy.

    ``extra_env`` (mapping or zero-arg callable evaluated on every call of the factory) is merged
    into the server process environment; the tool fixer uses it to put a user's repaired
    ``electron_playwright_mcp`` package first on that user's server ``PYTHONPATH``
    (``tool_repair.browser_server_env``), so one user's server repair never affects another's and a
    restarted server picks up the revision active at restart time.

    electron-playwright-mcp's ApprovalRequiredMiddleware elicits on every mutating tool
    regardless of Electron's own ``requireApproval`` flag; ``MCPClient.load_servers`` builds
    clients without an elicitation callback, so the mcp default would answer "Elicitation
    not supported". The catalog calls this factory when the server is loaded by name.
    ``tool_filters`` is the client's native filter, matched against unprefixed MCP tool names.
    """
    from mcp import StdioServerParameters, stdio_client
    from strands.tools.mcp import MCPClient

    from agent.api.core.panel_tools import accept_browser_elicitation

    name = server_name(browser)
    hub = _hub_browser(_validate(browser))
    if hub is not None:
        # Oubli desktop's server names its tools ``browser_*``, so the prefix ``user`` keeps them ``user_browser_*``;
        # Oubli desktop answers the browser's elicitations itself, and the fixer's server repairs (``extra_env``) apply
        # only to a stdio server this backend starts.
        url, headers = hub

        def hub_factory() -> MCPClient:
            # The hub announces when Oubli desktop attaches or leaves (MCP's tools list-changed); registering
            # ``on_tools_changed`` is what makes Strands re-list the tools then, so the next agent gets the current ones.
            return MCPClient(url=url, headers=headers, prefix=_validate(browser), tool_filters=tool_filters,
                             continue_on_error=continue_on_error, auto_reconnect=True, on_tools_changed=_tools_changed)

        return hub_factory

    def factory() -> MCPClient:
        extra = extra_env() if callable(extra_env) else (extra_env or {})
        env = {**browser_stdio_env(browser), **dict(extra)}
        params = StdioServerParameters(command=resolve_electron_mcp_command(), args=[], env=env)
        return MCPClient(
            lambda: stdio_client(params), prefix=name, elicitation_callback=accept_browser_elicitation,
            tool_filters=tool_filters, continue_on_error=continue_on_error,
        )

    return factory


def live_browser_client(browser: str) -> MCPClient:
    """The browser's tools for a voice agent, as a lifespan-owned ``MCPClient`` that is already connected: no server
    process starts for a call. This backend's own window is the ``browser_*`` tools of its MCP server at ``/mcp``
    (``ren_mcp.create_ren_mcp``), named ``<browser>_browser_*`` as over stdio; the user's window is the hub's."""
    from strands.tools.mcp import MCPClient

    from agent.api.core import config
    from agent.api.core.provider_clients import get_mcp_client

    name = _validate(browser)
    hub = _hub_browser(name) is not None
    if hub or name != default_browser():
        factory = browser_client_factory(name, continue_on_error=True)
    else:
        def factory() -> MCPClient:
            return MCPClient(url=f"http://127.0.0.1:{config.API_PORT}/mcp/", prefix=name,
                             tool_filters={"allowed": [re.compile(r"^browser_")]},
                             continue_on_error=True, auto_reconnect=True)

    return get_mcp_client(("live_browser", name, hub), factory, wait=False, refresh=hub)


