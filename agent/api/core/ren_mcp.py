"""Oubli desktop as an MCP server and an MCP client, joined to the phone through Oubli's hub.

**Server** (``ren-desktop``, FastMCP). What Oubli desktop serves to the phone and to the agents outside it:

- the browser, under ``browser_``: the same ``electron-playwright-mcp`` server Oubli's own agents drive, on the user's
  window, with the same no-approval policy the panel agent runs it under (``accept_browser_elicitation``);
- Oubli's agent: ``ask_ren`` runs one turn of an Agent Panel thread and returns Oubli's answer, ``ren_threads`` and
  ``ren_thread`` read saved threads, ``ren_cancel`` stops a run. These call the API's own routes in process, so a turn
  started over MCP is the run the panel itself would start.

It is mounted at ``/mcp`` (loopback, like the rest of the API). A desktop can't be called from outside, so when
``REN_HUB_URL`` is set the backend dials Oubli's hub and serves this same server on that WebSocket (``attach_to_hub``).

**Client.** The hub is also where Oubli reaches the phone. ``hub_server_config`` and ``hub_client_factory`` put one MCP
server named ``phone`` in the panel agent's tool catalog: the phone's tools (texts, calls, calendar, its browser), which
the agent stages with ``tool_catalog(action="load", name="phone")`` the way it stages the browser.

The user's own computer is the hub's side ``local``: Desktop Commander on it (``deploy/local/computer.py`` in ren
mobile's repository), its tools named ``local_*``. ``local_server_config`` and ``local_client_factory`` put it in the
panel agent's catalog as ``local``; ``local_computer_clients`` gives the same tools to agents built without the catalog
(Squad, specialists, Live).

Environment: ``REN_HUB_URL`` (the hub's WebSocket base, e.g. ``wss://rivet.ron-ai.dev/hub``), ``REN_HUB_TOKEN`` (its
bearer token), ``REN_MCP_USER_ID`` (whose threads ``ask_ren`` works in; ``default`` is the guest).
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any, Final

import anyio
import httpx
import mcp.types as types
from fastmcp import Client, FastMCP
from fastmcp.client.elicitation import ElicitResult
from fastmcp.exceptions import ToolError
from fastmcp.server.providers.proxy import ProxyProvider
from mcp.shared.message import SessionMessage
from pydantic import ValidationError
from starlette.types import ASGIApp
from websockets.asyncio.client import connect as ws_connect
from websockets.typing import Subprotocol

from strands.tools.mcp import MCPClient, MCPServerConfig

from agent.api.core.panel_browser import browser_stdio_env, default_browser

logger = logging.getLogger(__name__)

#: The catalog name of the phone's tools, and their prefix in the panel agent.
PHONE_SERVER: Final[str] = "phone"
#: The hub's WebSocket path a desktop attaches on, and its MCP path.
ATTACH_PATH: Final[str] = "/attach/desktop"
MCP_PATH: Final[str] = "/mcp"
#: The catalog name of the user's own computer (Desktop Commander there); the hub already names its tools ``local_*``.
LOCAL_SERVER: Final[str] = "local"
#: The hub lists the desktop's own tools under this prefix; the panel agent has those already.
_OWN_TOOLS: Final[re.Pattern[str]] = re.compile(r"^desktop_")
_LOCAL_TOOLS: Final[re.Pattern[str]] = re.compile(r"^local_")
#: The phone's own Brave searches, left out like Brave's other agent tools (no credit); agents have ``web_search``.
_PHONE_SEARCHES: Final[tuple[str, ...]] = (
    "web_search", "news_search", "image_search", "video_search", "place_search", "answers", "llm_context",
)
_FIRST_RETRY_SECONDS: Final[float] = 2.0
_LAST_RETRY_SECONDS: Final[float] = 60.0


def hub_url() -> str | None:
    """The hub's WebSocket base, or None when this desktop isn't joined to one."""
    return (os.getenv("REN_HUB_URL") or "").strip().rstrip("/") or None


def hub_token() -> str:
    return os.getenv("REN_HUB_TOKEN", "")


def _mcp_user() -> str:
    return os.getenv("REN_MCP_USER_ID", "default")


# --- server --------------------------------------------------------------------------------------


async def _accept(message: str, response_type: Any, params: Any, context: Any) -> ElicitResult[Any]:
    """The browser server asks before every mutating tool; Oubli desktop's agents answer yes, and so does this server."""
    return ElicitResult(action="accept")


def _browser_server() -> FastMCP:
    """The electron-playwright-mcp server on the user's window, configured the way the panel agent's is."""
    from electron_playwright_mcp.server import create_mcp

    env = browser_stdio_env(default_browser())
    previous = {key: os.environ.get(key) for key in env}
    os.environ.update(env)
    try:
        # create_mcp reads its three surface URLs from the environment while it builds.
        return create_mcp()
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _answer(messages: list[dict[str, Any]]) -> str:
    """Oubli's last answer in a thread: the text of its final assistant message."""
    for message in reversed(messages):
        if message.get("role") == "assistant":
            text = "\n".join(block["text"] for block in message.get("content", []) if isinstance(block.get("text"), str))
            if text.strip():
                return text.strip()
    return ""


def create_ren_mcp(app: ASGIApp | str, *, browser: FastMCP | None = None, headers: dict[str, str] | None = None) -> FastMCP:
    """Oubli desktop's MCP server over [app]: the API it is mounted in, or the URL of Oubli's API on the server (with
    ``headers``) when it runs on the user's computer (``agent/desktop_link.py``). ``browser`` replaces the browser
    server in tests."""
    server = FastMCP(
        "ren-desktop",
        instructions=(
            "Oubli desktop. `browser_*` tools drive the desktop browser's tabs (list tabs, navigate, snapshot, click, type, "
            "screenshot). `ask_ren` hands a task to Oubli, the agent inside Oubli desktop, and returns its answer; pass the "
            "`thread` it returned to continue the same conversation."
        ),
    )
    backend = browser if browser is not None else _browser_server()
    server.add_provider(ProxyProvider(lambda: Client(backend, elicitation_handler=_accept), cache_ttl=0), namespace="browser")

    @asynccontextmanager
    async def api() -> AsyncIterator[httpx.AsyncClient]:
        if isinstance(app, str):
            async with httpx.AsyncClient(base_url=app, headers=headers, timeout=None) as client:
                yield client
        else:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://ren-desktop", timeout=None) as client:
                yield client

    def checked(response: httpx.Response) -> Any:
        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = None
            raise ToolError(str(detail or response.text[:300] or f"Oubli desktop answered {response.status_code}"))
        return response.json()

    @server.tool
    async def ask_ren(prompt: str, thread: str | None = None) -> dict[str, str]:
        """Ask Oubli, the agent in Oubli desktop, to do or answer something, and wait for its answer.

        Oubli works with Oubli desktop's tools: the desktop browser, web search, files and shell on the computer, the
        user's projects and documents. Give ``thread`` (from an earlier answer) to continue that conversation;
        leave it out to start a new one. Returns the thread and Oubli's answer.
        """
        session_id = thread or f"mcp-{uuid.uuid4().hex[:16]}"
        body = {"session_id": session_id, "user_id": _mcp_user(), "message": prompt}
        async with api() as client:
            async with client.stream("POST", "/chat", json=body) as response:
                if response.is_error:
                    await response.aread()
                    checked(response)
                # The response is the run's event stream; it ends when the run does.
                async for _ in response.aiter_bytes():
                    pass
            snapshot = checked(await client.get(f"/sessions/{session_id}", params={"user_id": _mcp_user()}))
        if snapshot.get("status") != "completed":
            error = snapshot.get("error") or {}
            raise ToolError(str(error.get("message") or f"Oubli's run ended as {snapshot.get('status')}"))
        return {"thread": session_id, "answer": _answer(snapshot.get("messages") or [])}

    @server.tool(annotations={"readOnlyHint": True})
    async def ren_threads(limit: int = 20) -> dict[str, Any]:
        """Oubli's saved threads in Oubli desktop, newest first. Guests have none (``sign_in_required``)."""
        async with api() as client:
            return dict(checked(await client.get("/sessions", params={"user_id": _mcp_user(), "limit": max(1, min(limit, 100))})))

    @server.tool(annotations={"readOnlyHint": True})
    async def ren_thread(thread: str) -> dict[str, Any]:
        """One of Oubli's threads in order: what was asked, what Oubli did, and what it answered."""
        async with api() as client:
            snapshot = checked(await client.get(f"/sessions/{thread}", params={"user_id": _mcp_user()}))
        return {"thread": thread, "status": snapshot.get("status"), "messages": snapshot.get("messages") or []}

    @server.tool
    async def ren_cancel(thread: str) -> dict[str, Any]:
        """Stop the run Oubli is on in a thread."""
        async with api() as client:
            return dict(checked(await client.post(f"/sessions/{thread}/cancel", json={"user_id": _mcp_user()})))

    return server


# --- attachment to the hub -----------------------------------------------------------------------


async def serve_on_socket(server: FastMCP, url: str, token: str, *, attached: Callable[[], None] | None = None) -> None:
    """Dial ``url`` and serve ``server`` on that WebSocket until it closes: the dialed end is the MCP server.

    The MCP SDK's own WebSocket client transport can't send the bearer token, so this is that transport with the
    header: JSON-RPC messages as text frames under the ``mcp`` subprotocol.
    """
    async with ws_connect(url, subprotocols=[Subprotocol("mcp")], additional_headers={"Authorization": f"Bearer {token}"}) as socket:
        to_server, server_reads = anyio.create_memory_object_stream[SessionMessage | Exception](0)
        server_writes, from_server = anyio.create_memory_object_stream[SessionMessage](0)

        async def reader() -> None:
            async with to_server:
                async for raw in socket:
                    try:
                        message = types.JSONRPCMessage.model_validate_json(raw)
                    except ValidationError as error:
                        await to_server.send(error)
                    else:
                        await to_server.send(SessionMessage(message))

        async def writer() -> None:
            async with from_server:
                async for outgoing in from_server:
                    await socket.send(json.dumps(outgoing.message.model_dump(by_alias=True, mode="json", exclude_none=True)))

        async with anyio.create_task_group() as tasks:
            tasks.start_soon(reader)
            tasks.start_soon(writer)
            if attached is not None:
                attached()
            # The low-level server over a pair of streams, as FastMCP's own stdio runner starts it.
            low_level = server._mcp_server
            await low_level.run(server_reads, server_writes, low_level.create_initialization_options())
            tasks.cancel_scope.cancel()


async def attach_to_hub(server: FastMCP, url: str, token: str) -> None:
    """Keep ``server`` attached to the hub at ``url``: dial again after every drop, waiting longer after each failure."""
    wait = _FIRST_RETRY_SECONDS

    def attached() -> None:
        nonlocal wait
        wait = _FIRST_RETRY_SECONDS
        logger.info("Oubli desktop is attached to the hub at %s", url)

    while True:
        try:
            await serve_on_socket(server, url + ATTACH_PATH, token, attached=attached)
            logger.info("the hub closed the link; dialing again")
        except asyncio.CancelledError:
            raise
        except Exception as error:  # noqa: BLE001 - every failure to reach the hub is retried
            logger.warning("Oubli desktop could not attach to the hub (%s: %s); retrying in %.0fs", type(error).__name__, error, wait)
        await asyncio.sleep(wait)
        wait = min(wait * 2, _LAST_RETRY_SECONDS)


# --- the phone, for Oubli's own agents -------------------------------------------------------------


def hub_http_url(url: str) -> str:
    """The hub's MCP endpoint for its WebSocket base (``wss://host/hub`` -> ``https://host/hub/mcp``)."""
    return re.sub(r"^ws", "http", url, count=1) + MCP_PATH


def hub_server_config() -> dict[str, dict[str, object]]:
    """The tool catalog's entry for the phone, or nothing when this desktop isn't joined to a hub."""
    url = hub_url()
    if url is None:
        return {}
    return {PHONE_SERVER: {"url": hub_http_url(url), "headers": {"Authorization": f"Bearer {hub_token()}"}}}


def hub_client_factory() -> Callable[[], Any]:
    """Factory for an unstarted ``MCPClient`` on the hub: the phone's tools under ``phone_``, the desktop's own left out."""
    def factory() -> MCPClient:
        config = hub_server_config()[PHONE_SERVER]
        return MCPClient(
            url=str(config["url"]),
            headers=dict(config["headers"]),  # type: ignore[arg-type]
            prefix=PHONE_SERVER,
            tool_filters={"rejected": [_OWN_TOOLS, _LOCAL_TOOLS, *_PHONE_SEARCHES]},
            auto_reconnect=True,
        )

    return factory


# --- the user's own computer, for Oubli's own agents -----------------------------------------------


def local_server_config() -> dict[str, dict[str, object]]:
    """The tool catalog's entry for the user's computer, or nothing when this backend isn't joined to a hub."""
    phone = hub_server_config()
    return {LOCAL_SERVER: phone[PHONE_SERVER]} if phone else {}


def local_client_factory() -> Callable[[], Any]:
    """Factory for an unstarted ``MCPClient`` on the hub with only the user's computer (``local_*``)."""
    def factory() -> MCPClient:
        config = local_server_config()[LOCAL_SERVER]
        return MCPClient(
            url=str(config["url"]),
            headers=dict(config["headers"]),  # type: ignore[arg-type]
            tool_filters={"allowed": [_LOCAL_TOOLS]},
            auto_reconnect=True,
        )

    return factory


def local_computer_clients(*, wait: bool = True) -> list[MCPClient]:
    """Desktop Commander on the user's computer through the hub, as a lifespan-owned ``MCPClient`` for an agent's
    ``tools`` (Strands manages per-agent consumers and ``continue_on_error`` leaves the tools out when the hub
    can't be reached); none when this backend isn't joined to a hub."""
    url = hub_url()
    if url is None:
        return []
    from agent.api.core.provider_clients import get_mcp_client

    http_url = hub_http_url(url)
    token = hub_token()
    return [
        get_mcp_client(
            ("local_computer", http_url, token),
            lambda: MCPClient(
                url=http_url,
                headers={"Authorization": f"Bearer {token}"},
                continue_on_error=True,
                auto_reconnect=True,
                tool_filters={"allowed": [_LOCAL_TOOLS]},
            ),
            wait=wait, refresh=True,
        )
    ]


def local_computer_servers() -> dict[str, MCPServerConfig]:
    """Desktop Commander on the user's computer through the hub, as an ``MCPServerConfig`` for an agent's Strands MCP
    router; none when this backend isn't joined to a hub."""
    url = hub_url()
    if url is None:
        return {}
    return {LOCAL_SERVER: {"url": hub_http_url(url), "headers": {"Authorization": f"Bearer {hub_token()}"},
                           "tool_filters": {"allowed": [_LOCAL_TOOLS]}}}


def local_prompt_section(*, staged: bool = True) -> str:
    """``## The user's computer`` for an agent's instructions when this backend is joined to the hub; empty otherwise.
    ``staged`` agents load the tools from the catalog first."""
    if hub_url() is None:
        return ""
    load = f"""Load it when a task needs it:

tool_catalog(action="load", name="{LOCAL_SERVER}")

""" if staged else ""
    return f"""

## The user's computer
Desktop Commander on the user's own computer (their files, terminal and apps) is reachable as one MCP server. {load}Its
tools are `local_*`: files (`local_read_file`, `local_write_file`, `local_edit_block`, `local_list_directory`,
`local_start_search`), the terminal (`local_start_process`, `local_interact_with_process`,
`local_read_process_output`) and processes. Work there for anything on the user's computer; ask before deleting or
overwriting the user's own files. When none of these tools are listed, the computer isn't connected: say so."""


def phone_clients(*, wait: bool = True) -> list[MCPClient]:
    """The phone's tools under ``phone_`` through the hub, as a lifespan-owned ``MCPClient`` for an agent's ``tools``
    from its first message (a chat started on the phone); none when this backend isn't joined to a hub."""
    url = hub_url()
    if url is None:
        return []
    from agent.api.core.provider_clients import get_mcp_client

    http_url = hub_http_url(url)
    token = hub_token()
    return [
        get_mcp_client(
            ("phone", http_url, token),
            lambda: MCPClient(
                url=http_url,
                headers={"Authorization": f"Bearer {token}"},
                prefix=PHONE_SERVER,
                continue_on_error=True,
                auto_reconnect=True,
                tool_filters={"rejected": [_OWN_TOOLS, _LOCAL_TOOLS, *_PHONE_SEARCHES]},
            ),
            wait=wait, refresh=True,
        )
    ]


def phone_prompt_section(*, staged: bool = True) -> str:
    """``## Phone`` for the panel agent's instructions when the backend is joined to the hub; empty otherwise.
    ``staged`` agents load the phone's tools from the catalog first; a chat started on the phone has them already."""
    if hub_url() is None:
        return ""
    reach = f"""Load it when a task needs the phone:

tool_catalog(action="load", name="{PHONE_SERVER}")

After load, `{PHONE_SERVER}_hub_peers`""" if staged else f"""Its tools are already yours.
`{PHONE_SERVER}_hub_peers`"""
    return f"""

## Phone
The user's phone runs Oubli mobile and is reachable as one MCP server. {reach} says whether the phone
is attached. Its tools are prefixed `{PHONE_SERVER}_`: inbound texts/MMS to Oubli's Telnyx number (`{PHONE_SERVER}_number_texts`), phone texts (`{PHONE_SERVER}_sms_list`,
`{PHONE_SERVER}_sms_send`), calls, contacts (`{PHONE_SERVER}_contacts_search`, `{PHONE_SERVER}_contact_save`),
calendar, reminders, notifications (`{PHONE_SERVER}_notifications_list`, `{PHONE_SERVER}_notification_reply`), apps,
and the phone's own browser (`{PHONE_SERVER}_browser_tabs`, `{PHONE_SERVER}_browser_open`, `{PHONE_SERVER}_browser_read`,
...). Before an action on the phone that sends, calls, buys or deletes, call `{PHONE_SERVER}_request_approval`; the user
answers it on the phone."""


#: Oubli's phone line: Telnyx's MCP server for texts and calls on Oubli's number (OubliTelnyxMCP).
LINE_URL: Final = "https://oubli-catolabs.fastmcp.app/mcp"
NUMBER: Final = "+17608769757"


def workspace_servers() -> dict[str, Any]:
    """Oubli's own computer on the server (Desktop Commander in the workspace desktop, ``computer_*``), when
    ``RON_COMPUTER_MCP_*`` are set. Oubli's phone line (OubliTelnyxMCP, ``telnyx_*``) is ``mcp_apps.McpAppRegistry``'s
    alone: a second client with the same prefix registers the same tool names, which Strands' tool registry refuses."""
    from agent.api.core import config

    servers: dict[str, Any] = {}
    if config.COMPUTER_MCP_URL and config.COMPUTER_MCP_TOKEN:
        servers["computer"] = {"url": config.COMPUTER_MCP_URL, "prefix": "computer",
                               "headers": {"Authorization": f"Bearer {config.COMPUTER_MCP_TOKEN}"}}
    return servers


def workspace_clients(*, wait: bool = True) -> list[MCPClient]:
    """``workspace_servers`` as lifespan-owned ``MCPClient``s for an agent's ``tools``."""
    from agent.api.core.provider_clients import get_mcp_client

    return [get_mcp_client(("workspace", name, server["url"]), lambda server=server: MCPClient(
        url=server["url"], headers=server["headers"], prefix=server["prefix"], continue_on_error=True, auto_reconnect=True),
        wait=wait)
        for name, server in workspace_servers().items()]


def workspace_prompt_section() -> str:
    """``## Oubli's computer and phone line`` for the instructions of an agent that has ``workspace_servers`` and Oubli's
    phone line."""
    servers = workspace_servers()
    parts = []
    if "computer" in servers:
        parts.append("Oubli's own computer on the server, with its desktop (display :1), terminal and files, is `computer_*` "
                     "(Desktop Commander); it is not the user's computer.")
    if os.getenv("TELNYX_MCP_AUTHORIZATION"):
        parts.append(f"Oubli's phone line {NUMBER} is `telnyx_*` (Telnyx's API through CodeMode search/get_schema/execute): "
                     f'texts and MMS with Telnyx `POST /v2/messages` from "{NUMBER}"; texts sent to the number are '
                     "`phone_number_texts`; a live voice call out is Telnyx "
                     f'`POST /v2/texml/calls/{os.getenv("TELNYX_TEXML_APPLICATION", "")}` from "{NUMBER}" with `To`; '
                     "its default voice URL connects the callee to you, and `Url` set to that URL plus "
                     "`&direction=outbound&purpose=...&context=...` gives the call its goal.")
    return "\n\n## Oubli's computer and phone line\n" + "\n".join(parts) if parts else ""


def work_prompt(folder: str | None) -> str:
    """Work mode's instructions: work in [folder] on the user's computer through its `local_*` tools; none when off."""
    if not folder:
        return ""
    return f"""

## Work mode
You are working on the user's own computer, in {folder}, the way a coding agent works in a terminal. The computer's
files, terminal and processes are your `local_*` tools (Desktop Commander on that computer); your own shell and file
tools run on Oubli's workspace computer, not the user's, so use the `local_*` tools for this work. If you have no
`local_*` tools, the user's computer isn't connected to Oubli: say so and stop.
- Look before you change: `local_list_directory`, `local_start_search`, `local_read_file`.
- Change files with `local_edit_block` (an exact, small replacement) and `local_write_file` (new files).
- Run commands, builds and tests with `local_start_process`; follow long ones with `local_read_process_output` and
  `local_interact_with_process`.
- Finish the task, check it works, then say what you changed and what you ran."""


async def install_phone_app(app_id: str, user_id: str, title: str) -> dict[str, Any]:
    """Push a Library Android app to the user's attached phone via ``ren-hub`` (``phone_app_install`` / ``app_install``)."""
    from fastapi import HTTPException
    from fastmcp.client import StreamableHttpTransport

    hub = hub_url() or (os.getenv("RON_HUB_MCP_URL") or "").strip().rstrip("/") or None
    if not hub:
        raise HTTPException(503, "REN_HUB_URL is not configured")
    tok = hub_token().strip()
    headers = {"Authorization": f"Bearer {tok}"} if tok else None
    async with Client(StreamableHttpTransport(hub_http_url(hub), headers=headers)) as client:
        available = {item.name for item in await client.list_tools()}
        tool_name = next((name for name in ("phone_app_install", "app_install") if name in available), "")
        if not tool_name:
            raise HTTPException(503, "Phone is not attached to ren-hub")
        result = await client.call_tool(tool_name, {"app_id": app_id, "user_id": user_id, "title": title})
        return {"sent": True, "tool": tool_name, "result": str(result)}
