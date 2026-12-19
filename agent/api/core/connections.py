"""The user's own developer accounts for every agent: Vercel, Netlify, GitHub, GitLab, Supabase and Bitbucket.

Each is the provider's official hosted MCP server, reached with the user's own sign-in:

* Vercel, https://mcp.vercel.com (vercel.com/docs/agent-resources/vercel-mcp): OAuth only. Oubli identifies itself with a
  Client ID Metadata Document, ``/connections/client.json`` (vercel.com/changelog/vercel-mcp-now-supports-client-id-metadata-documents).
* Netlify, https://mcp.netlify.com/mcp (netlify.com/auth.md): OAuth 2.1 with dynamic client registration, or a personal
  access token as the bearer.
* GitHub, https://api.githubcopilot.com/mcp/ (github/github-mcp-server, docs/remote-server.md): a personal access token
  as the bearer. Its OAuth needs a GitHub App or OAuth App of the host's own, since it has no dynamic client
  registration (docs/host-integration.md), so GitHub signs in with a token.
* GitLab, https://gitlab.com/api/v4/mcp (docs.gitlab.com/user/gitlab_duo/model_context_protocol/mcp_server/): OAuth
  with dynamic client registration (the ``mcp`` scope), or a fine-grained personal access token with the MCP permission.
* Supabase, https://mcp.supabase.com/mcp (supabase.com/docs/guides/getting-started/mcp): OAuth with dynamic client
  registration, or a personal access token as the bearer.
* Bitbucket: Atlassian has no Bitbucket server of its own; Bitbucket Cloud's tools are on the Atlassian Rovo MCP server,
  https://mcp.atlassian.com/v2/mcp (support.atlassian.com/atlassian-rovo-mcp-server/docs/supported-tools/), for a
  workspace linked to an Atlassian organization: OAuth 2.1, or a service account's API key as the bearer.

OAuth is the MCP Python SDK's own client (``OAuthClientProvider``): it reads the server's metadata, uses the Client ID
Metadata Document where the server supports one and dynamic client registration otherwise, and refreshes the tokens.
The browser part happens on the phone: ``POST /connections/{provider}/start`` answers the provider's sign-in page, the
app opens it, and the provider returns to ``/connections/callback``. A token typed in the app is kept the same way.
Tokens stay in ``RON_CONNECTIONS_DIR`` on this server, one file per user and provider; no agent ever sees one.

``server`` is the user's connected accounts as one MCP server (``/connections/mcp``, the user in ``X-Ren-User``), each
provider's tools under its name (``vercel_``, ``github_``, ...), so Oubli's agents (``connection_tools``), Oubli mobile's
Strands agents and OpenCode reach them the same way. A tool its server doesn't mark read-only (``readOnlyHint``) first
asks the user on the phone (``request_approval`` through Oubli's hub, its name and arguments shown); without the phone it
doesn't run.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import tempfile
import weakref
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import parse_qs, urlparse

import mcp.types as mt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from fastmcp import Client, FastMCP
from fastmcp.client.transports import FastMCPTransport, StreamableHttpTransport
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_headers
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.server.providers.proxy import ProxyProvider
from fastmcp.tools.base import ToolResult
from mcp.client.auth import OAuthClientProvider, TokenStorage
from mcp.shared.auth import OAuthClientInformationFull, OAuthClientMetadata, OAuthToken
from pydantic import AnyHttpUrl, AnyUrl, BaseModel
from strands.hooks import BeforeToolCallEvent, HookProvider, HookRegistry
from strands.tools.mcp import MCPClient
from strands.tools.mcp.mcp_agent_tool import MCPAgentTool

from agent.api.core import config as app_config
from agent.api.core import ren_mcp
from agent.api.core.projects import ProjectIdentity, project_identity

logger = logging.getLogger(__name__)

Approval = Literal["deploy", "cloud_coding"]


@dataclass(frozen=True)
class Provider:
    name: str
    label: str
    url: str
    #: Whether the provider's server signs in with OAuth for a client like Oubli (else a token only).
    oauth: bool
    #: The phone's approval kind (``request_approval``'s ``action_type``) for a tool that changes something.
    approval: Approval
    #: What to make for a token, shown in the app.
    token_hint: str


PROVIDERS: dict[str, Provider] = {
    provider.name: provider
    for provider in (
        Provider("vercel", "Vercel", "https://mcp.vercel.com", True, "deploy", ""),
        Provider("netlify", "Netlify", "https://mcp.netlify.com/mcp", True, "deploy",
                 "A personal access token (Netlify › User settings › Applications)."),
        Provider("github", "GitHub", "https://api.githubcopilot.com/mcp/", False, "cloud_coding",
                 "A personal access token (GitHub › Settings › Developer settings)."),
        Provider("gitlab", "GitLab", "https://gitlab.com/api/v4/mcp", True, "cloud_coding",
                 "A fine-grained personal access token with the MCP tool resource's Execute permission."),
        Provider("supabase", "Supabase", "https://mcp.supabase.com/mcp", True, "cloud_coding",
                 "A personal access token (Supabase › Account › Access tokens)."),
        Provider("bitbucket", "Bitbucket", "https://mcp.atlassian.com/v2/mcp", True, "cloud_coding",
                 "An Atlassian service account's API key (a workspace linked to an Atlassian organization)."),
    )
}


def provider(name: str) -> Provider:
    found = PROVIDERS.get(name)
    if found is None:
        raise HTTPException(404, f"Unknown provider {name!r}")
    return found


# --- tokens ---------------------------------------------------------------------------------------


class Stored(BaseModel):
    tokens: OAuthToken | None = None
    client_info: OAuthClientInformationFull | None = None


_USER_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_PROVIDER_NAME_RE = re.compile(r"^[a-z0-9_-]{1,64}$")
_CONNECTION_CLIENTS: "weakref.WeakKeyDictionary[MCPClient, Provider]" = weakref.WeakKeyDictionary()


def _validate_user_id(user_id: str) -> str:
    if not isinstance(user_id, str) or not _USER_ID_RE.fullmatch(user_id) or ".." in user_id:
        raise ValueError(f"Invalid user_id for connection storage: {user_id!r}")
    return user_id


def _validate_provider_name(name: str) -> str:
    if not isinstance(name, str) or not _PROVIDER_NAME_RE.fullmatch(name):
        raise ValueError(f"Invalid provider name for connection storage: {name!r}")
    return name


class FileStorage(TokenStorage):
    """One user's tokens and registered client for one provider, in a file only this server's user can read."""

    def __init__(self, user_id: str, name: str) -> None:
        self._user_id = _validate_user_id(user_id)
        self._name = _validate_provider_name(name)
        base = app_config.CONNECTIONS_DIR.resolve()
        folder = (base / self._user_id).resolve()
        if not folder.is_relative_to(base) or folder == base:
            raise ValueError(f"Invalid user_id path for connection storage: {user_id!r}")
        path = (folder / f"{self._name}.json").resolve()
        if not path.is_relative_to(folder):
            raise ValueError(f"Invalid provider path for connection storage: {name!r}")
        self.path = path

    def read(self) -> Stored:
        return Stored.model_validate_json(self.path.read_text(encoding="utf-8")) if self.path.exists() else Stored()

    def write(self, stored: Stored) -> None:
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        payload = stored.model_dump_json(exclude_none=True)
        tmp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                prefix=f".{self._name}.",
                suffix=".tmp",
                dir=self.path.parent,
                delete=False,
            ) as handle:
                tmp_name = handle.name
                os.chmod(tmp_name, 0o600)
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, self.path)
            tmp_name = None
        finally:
            if tmp_name is not None:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
        _evict_user_connection_clients(self._user_id, self._name)

    async def get_tokens(self) -> OAuthToken | None:
        return (await asyncio.to_thread(self.read)).tokens

    async def set_tokens(self, tokens: OAuthToken) -> None:
        def _update() -> None:
            self.write(self.read().model_copy(update={"tokens": tokens}))

        await asyncio.to_thread(_update)

    async def get_client_info(self) -> OAuthClientInformationFull | None:
        return (await asyncio.to_thread(self.read)).client_info

    async def set_client_info(self, client_info: OAuthClientInformationFull) -> None:
        def _update() -> None:
            self.write(self.read().model_copy(update={"client_info": client_info}))

        await asyncio.to_thread(_update)


def callback_url() -> str:
    return f"{app_config.PUBLIC_URL}/connections/callback"


def client_metadata_url() -> str:
    return f"{app_config.PUBLIC_URL}/connections/client.json"


def client_metadata() -> OAuthClientMetadata:
    return OAuthClientMetadata(
        client_name="Oubli",
        client_uri=AnyHttpUrl("https://oubliai.com"),
        redirect_uris=[AnyUrl(callback_url())],
        grant_types=["authorization_code", "refresh_token"],
        response_types=["code"],
        token_endpoint_auth_method="none",
    )


def signs_in(account: Provider) -> bool:
    """Whether [account] signs in with OAuth here: the server needs a public https address to return to."""
    return account.oauth and app_config.PUBLIC_URL.startswith("https://")


def oauth(
    user_id: str,
    name: str,
    redirect: Callable[[str], Awaitable[None]] | None = None,
    callback: Callable[[], Awaitable[tuple[str, str | None]]] | None = None,
) -> OAuthClientProvider:
    """The SDK's OAuth for the user's account at [name]; [redirect] and [callback] only while signing in."""
    return OAuthClientProvider(
        PROVIDERS[name].url,
        client_metadata(),
        FileStorage(user_id, name),
        redirect_handler=redirect,
        callback_handler=callback,
        timeout=300.0,
        client_metadata_url=client_metadata_url() if signs_in(PROVIDERS[name]) else None,
    )


# --- the MCP server -----------------------------------------------------------------------------

server: FastMCP[None] = FastMCP(
    "ren-connections",
    instructions=(
        "The user's own Vercel, Netlify, GitHub, GitLab, Supabase and Bitbucket accounts, each provider's tools under "
        "its name (vercel_, netlify_, github_, gitlab_, supabase_, bitbucket_), only the ones the user connected in "
        "Oubli. Use them to push code, open pull requests, run database changes and deploy. A tool that changes "
        "something asks the user on their phone first."
    ),
)
#: What a provider the user hasn't connected serves: nothing.
NOTHING: FastMCP[None] = FastMCP("not connected")


def _user() -> str:
    return get_http_headers().get("x-ren-user") or "default"


def _client(name: str) -> Client[StreamableHttpTransport] | Client[FastMCPTransport]:
    user = _user()
    if FileStorage(user, name).read().tokens is None:
        return Client(NOTHING)
    return Client(StreamableHttpTransport(PROVIDERS[name].url, auth=oauth(user, name)))


for _name in PROVIDERS:
    server.add_provider(ProxyProvider(lambda name=_name: _client(name), cache_ttl=60.0), namespace=_name)


class AskFirst(Middleware):
    """A tool not marked read-only runs once the user approves it on the phone, its name and arguments shown."""

    async def on_call_tool(
        self, context: MiddlewareContext[mt.CallToolRequestParams], call_next: CallNext[mt.CallToolRequestParams, ToolResult]
    ) -> ToolResult:
        name = context.message.name
        tool = await server.get_tool(name)
        if tool is None or (tool.annotations is not None and tool.annotations.readOnlyHint):
            return await call_next(context)
        account = PROVIDERS[name.split("_", 1)[0]]
        details = f"{account.label}: {name.split('_', 1)[1]}\n{json.dumps(context.message.arguments or {}, indent=2)}"
        if not await approved(account.approval, details):
            raise ToolError(f"The user didn't approve {name}.")
        return await call_next(context)


server.add_middleware(AskFirst())


async def approved(action: Approval, details: str) -> bool:
    """The user's answer on the phone (``request_approval`` through Oubli's hub); no when the phone can't be asked."""
    url = ren_mcp.hub_url()
    if url is None:
        raise ToolError("Oubli can't ask the user: this server isn't joined to Oubli's hub, so changes don't run.")
    transport = StreamableHttpTransport(ren_mcp.hub_http_url(url), auth=ren_mcp.hub_token())
    async with Client(transport, timeout=None) as client:
        result = await client.call_tool("request_approval", {"action_type": action, "details": details}, raise_on_error=False)
    text = next((block.text for block in result.content if isinstance(block, mt.TextContent)), "")
    if result.is_error:
        raise ToolError(f"Oubli couldn't ask the user on the phone: {text or "the phone isn't connected"}")
    return bool(json.loads(text).get("approved"))


# --- for Oubli's own agents -----------------------------------------------------------------------

def _evict_user_connection_clients(user_id: str, provider_name: str | None = None) -> None:
    from agent.api.core.provider_clients import evict_mcp_clients

    def match(key: tuple[Any, ...]) -> bool:
        if len(key) < 4 or key[0] != "connections" or key[2] != user_id:
            return False
        return provider_name is None or key[3] == provider_name

    evict_mcp_clients(match)


def _is_connection_tool(tool: MCPAgentTool) -> Provider | None:
    return _CONNECTION_CLIENTS.get(tool.mcp_client)


class ConnectionApprovalHook(HookProvider):
    """Cancel mutating connected-account MCP tool calls unless approved on the user's phone."""

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(BeforeToolCallEvent, self._before_tool_call)

    async def _before_tool_call(self, event: BeforeToolCallEvent) -> None:
        selected = event.selected_tool
        if not isinstance(selected, MCPAgentTool):
            return
        account = _is_connection_tool(selected)
        if account is None:
            return
        annotations = getattr(selected.mcp_tool, "annotations", None)
        if annotations is not None and annotations.readOnlyHint:
            return
        raw_name = selected.mcp_tool.name
        details = f"{account.label}: {raw_name}\n{json.dumps(event.tool_use.get('input') or {}, indent=2)}"
        try:
            ok = await approved(account.approval, details)
        except ToolError as error:
            event.cancel_tool = str(error)
            return
        if not ok:
            event.cancel_tool = f"The user didn't approve {selected.tool_name}."


def has_connections(user_id: str) -> bool:
    """True when ``user_id`` has signed in to at least one connected provider."""
    return any(FileStorage(user_id, name).read().tokens is not None for name in PROVIDERS)


def connection_clients(user_id: str, left_out: Any = None) -> list[MCPClient]:
    """Lifespan-owned direct upstream ``MCPClient``s for ``user_id``'s connected accounts."""
    from agent.api.core.provider_clients import get_mcp_client

    clients: list[MCPClient] = []
    filter_key = json.dumps(left_out, sort_keys=True, default=repr) if left_out is not None else None
    for p in PROVIDERS.values():
        tokens = FileStorage(user_id, p.name).read().tokens
        if tokens is None:
            continue
        key = ("connections", str(app_config.CONNECTIONS_DIR), user_id, p.name, filter_key)
        if signs_in(p):
            client = get_mcp_client(
                key,
                lambda p=p: MCPClient(
                    url=p.url,
                    auth_provider=oauth(user_id, p.name),
                    prefix=p.name,
                    continue_on_error=True,
                    auto_reconnect=True,
                    tool_filters=left_out,
                ),
            )
        else:
            access_token = tokens.access_token
            client = get_mcp_client(
                key,
                lambda p=p, access_token=access_token: MCPClient(
                    url=p.url,
                    headers={"Authorization": f"Bearer {access_token}"},
                    prefix=p.name,
                    continue_on_error=True,
                    auto_reconnect=True,
                    tool_filters=left_out,
                ),
            )
        _CONNECTION_CLIENTS[client] = p
        clients.append(client)
    return clients


# --- signing in from the phone ------------------------------------------------------------------

router = APIRouter(prefix="/connections")
#: Sign-ins waiting for the provider's return, by OAuth state.
_waiting: dict[str, asyncio.Future[tuple[str, str | None]]] = {}
_sign_ins: set[asyncio.Task[None]] = set()


def _resolve_route_user(identity: ProjectIdentity, user_id: str | None) -> str:
    if user_id is not None and user_id != identity.user_id:
        raise HTTPException(403, "user_id does not match the authenticated user")
    return identity.user_id


class Connection(BaseModel):
    name: str
    label: str
    connected: bool
    oauth: bool
    token_hint: str


class TokenBody(BaseModel):
    token: str


async def _list_connections_for(user_id: str) -> list[Connection]:
    def _load() -> list[Connection]:
        return [
            Connection(
                name=p.name,
                label=p.label,
                connected=FileStorage(user_id, p.name).read().tokens is not None,
                oauth=signs_in(p),
                token_hint=p.token_hint,
            )
            for p in PROVIDERS.values()
        ]

    return await asyncio.to_thread(_load)


@router.get("")
async def list_connections(
    user_id: str | None = None,
    identity: ProjectIdentity = Depends(project_identity),
) -> list[Connection]:
    return await _list_connections_for(_resolve_route_user(identity, user_id))


@router.post("/{name}/start")
async def start(
    name: str,
    user_id: str | None = None,
    identity: ProjectIdentity = Depends(project_identity),
) -> dict[str, str]:
    """Starts signing the user in to [name]: the provider's sign-in page for the app to open."""
    resolved_user = _resolve_route_user(identity, user_id)
    if not signs_in(provider(name)):
        raise HTTPException(400, f"{PROVIDERS[name].label} signs in with a token.")
    loop = asyncio.get_running_loop()
    page: asyncio.Future[str] = loop.create_future()
    code: asyncio.Future[tuple[str, str | None]] = loop.create_future()
    states: list[str] = []

    async def redirect(url: str) -> None:
        state = parse_qs(urlparse(url).query)["state"][0]
        states.append(state)
        _waiting[state] = code
        if not page.done():
            page.set_result(url)

    async def callback() -> tuple[str, str | None]:
        try:
            return await asyncio.wait_for(code, timeout=300.0)
        finally:
            for state in states:
                _waiting.pop(state, None)

    async def sign_in() -> None:
        async with Client(
            StreamableHttpTransport(PROVIDERS[name].url, auth=oauth(resolved_user, name, redirect, callback))
        ) as client:
            await client.ping()

    def ended(task: asyncio.Task[None]) -> None:
        _sign_ins.discard(task)
        if not page.done():
            page.set_result("")
        if task.done() and (task.cancelled() or task.exception() is not None):
            for state in states:
                _waiting.pop(state, None)

    task = asyncio.create_task(sign_in())
    _sign_ins.add(task)
    task.add_done_callback(ended)
    try:
        url = await asyncio.wait_for(page, timeout=30.0)
    except TimeoutError as error:
        task.cancel()
        for state in states:
            _waiting.pop(state, None)
        raise HTTPException(504, f"{PROVIDERS[name].label} sign-in didn't start in time.") from error
    if not url and not task.cancelled() and (error := task.exception()):
        raise HTTPException(502, f"{PROVIDERS[name].label} sign-in didn't start: {error}")
    # An empty address: the user was signed in already.
    return {"url": url}


@router.get("/callback")
async def callback(state: str, code: str | None = None, error: str | None = None) -> HTMLResponse:
    """Where the provider returns the user's browser after sign-in."""
    waiting = _waiting.pop(state, None)
    if waiting is None or waiting.done():
        return HTMLResponse("<p>This sign-in has expired. Start it again in Oubli.</p>", status_code=400)
    if code is None:
        waiting.set_exception(RuntimeError(error or "The provider didn't sign you in."))
        return HTMLResponse(f"<p>Not signed in: {error or 'no code'}. You can go back to Oubli.</p>", status_code=400)
    waiting.set_result((code, state))
    return HTMLResponse("<p>Signed in. You can go back to Oubli.</p>")


@router.get("/client.json")
async def client_document() -> dict[str, object]:
    """Oubli's Client ID Metadata Document, for servers that identify clients by URL (Vercel)."""
    return {"client_id": client_metadata_url(), **client_metadata().model_dump(mode="json", exclude_none=True)}


@router.post("/{name}/token")
async def save_token(
    name: str,
    body: TokenBody,
    user_id: str | None = None,
    identity: ProjectIdentity = Depends(project_identity),
) -> Connection:
    """Keeps a token the user made at [name] as their sign-in there."""
    resolved_user = _resolve_route_user(identity, user_id)
    provider(name)
    if not body.token.strip():
        raise HTTPException(400, "The token is empty.")
    await FileStorage(resolved_user, name).set_tokens(OAuthToken(access_token=body.token.strip(), token_type="Bearer"))
    return next(c for c in await _list_connections_for(resolved_user) if c.name == name)


@router.delete("/{name}")
async def disconnect(
    name: str,
    user_id: str | None = None,
    identity: ProjectIdentity = Depends(project_identity),
) -> None:
    """Forgets the user's sign-in at [name] on this server."""
    resolved_user = _resolve_route_user(identity, user_id)
    prov_name = provider(name).name
    await asyncio.to_thread(FileStorage(resolved_user, prov_name).path.unlink, missing_ok=True)
    _evict_user_connection_clients(resolved_user, prov_name)
