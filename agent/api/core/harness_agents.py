"""Specialist agents: strands_harness ``create_harness`` from its own portable config, stored in Supabase, served over A2A.

- The definition IS the harness's portable agent config (``define_harness_agent_config``), written by
  the model and stored verbatim in the Supabase table ``harness_agents``
  (``supabase/migrations/011_harness_agents.sql``) through the official ``supabase`` client with the
  backend's ``SUPABASE_SERVICE_ROLE_KEY``, filtered by ``owner_id``. Guests (non-UUID user ids such as
  ``default``) must sign in.
- Construction is ``harness_agent_kwargs_from_config(config, base_dir=<tool library>)`` ->
  ``create_harness``: library tools are harness module references
  (``{"module": "./<tool_catalog path>", "export": "<name>"}``, imported by the harness off
  ``sys.path``). A model string whose provider is one of Ron's (``panel_agent.PROVIDERS``:
  mistral, xai, gemini, nim, telnyx, openai, anthropic) is built by Ron's composition root
  ``build_model`` (each provider's native Strands ``Model``) and
  passed as ``create_harness(model=<Model>)``, which the harness accepts natively; any other harness
  model string (``bedrock/``, ``google/``, ...) is resolved by the harness.
- At build time Ron sets two harness options per run, never stored: ``session`` off (each A2A
  context is its own conversation; Ron's A2A server rejects checkpointing) and, when memory is on,
  the owner's second brain and the agent's own journal, in the folder its name gives it
  (``dreaming.agent_memory``; the harness default ``./.agent/memory`` is the process cwd, shared by
  every user).
- Through ``create_harness(tools=...)``, the harness's documented seam for instances, Ron adds the
  native A2A client tools every Ron agent carries and, for ``mcpServers`` keys ``user_browser`` /
  ``cloud_browser``, Ron's browser ``MCPClient`` from ``browser_client_factory``. NOT NATIVE:
  ``MCPServerConfig`` has no elicitation callback, and electron-playwright-mcp's approval tools need one.
- A2A: ``HarnessA2AHost`` (mounted at ``/a2a/agents``) serves every stored agent with a native
  ``A2AServer`` at ``<PANEL_A2A_URL>/agents/<id>``. NOT NATIVE: the SDK serves one agent per
  ``A2AServer``, so the host builds that server on first request and rebuilds it when the row changes.
  Like ``/a2a`` it is loopback-only and must never be added to the ngrok allowlist.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any
from uuid import UUID

import httpx
from strands import tool
from strands.memory import MemoryManager
from strands.types.tools import AgentTool
from strands_harness import build_system_prompt
from strands_harness import create_harness as harness_factory
from strands_harness import defaults as harness_defaults
from strands_harness import define_harness_agent_config, harness_agent_kwargs_from_config

from agent.api.core.a2a_tools import RESEARCH_SPECIALIST_ID
from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.dreaming import MEMORY_PROTOCOL, brain_memory

RESEARCH_SPECIALIST_NAME = "SDK & Codebase Research Specialist"
RESEARCH_SPECIALIST_DESCRIPTION = (
    "Read-only SDK, codebase, and official-docs investigator citing exact file:line sources and official doc URLs."
)
RESEARCH_SPECIALIST_INSTRUCTIONS = (
    "You are Oubli's read-only SDK & Codebase Research Specialist. Before making any technical claim about an API, "
    "signature, parameter, type, default, or runtime behavior, verify it directly and cite BOTH the exact "
    "`file:line` in the installed SDK/repository source (`read` or `shell`) AND the official documentation "
    "URL (`web_fetch` or web search). Never guess from memory and never modify files."
)


def research_specialist_listing() -> dict[str, Any]:
    return {
        "id": RESEARCH_SPECIALIST_ID,
        "name": RESEARCH_SPECIALIST_NAME,
        "description": RESEARCH_SPECIALIST_DESCRIPTION,
        "a2a_url": agent_url(RESEARCH_SPECIALIST_ID),
        "updated_at": None,
        "builtin": True,
        "config": {
            "name": RESEARCH_SPECIALIST_NAME,
            "description": RESEARCH_SPECIALIST_DESCRIPTION,
            "instructions": RESEARCH_SPECIALIST_INSTRUCTIONS,
        },
    }


def build_research_specialist(
    user_id: str = "default",
    *,
    model: Any = None,
    plugins: list[Any] | None = None,
    connect_mcp: bool = True,
    **agent_kwargs: Any,
) -> Any:
    """Native ``create_harness`` read-only SDK & Codebase Research Specialist."""
    from strands.vended_plugins.todos import Todos
    from agent.api.core.next_provider import routed
    from agent.api.core.panel_agent import build_model, context_manager, default_selection
    from agent.api.core.web_tools import QUICKWIT_PROMPT, hosted_web_clients, search_in_background, web_tools
    from agent.api.core.provider_clients import connected_mcp_clients

    if model is None:
        selection = default_selection()
        if selection is None:
            raise RuntimeError("No AI model provider is configured for SDK & Codebase Research Specialist")
        model = routed(build_model(selection[0], selection[1]), selection[0])
    tools: list[Any] = [*web_tools(), *(connected_mcp_clients(hosted_web_clients(wait=False)) if connect_mcp else [])]
    extra_tools = list(agent_kwargs.pop("tools", ()))
    merged_plugins = ensure_pacific_clock([Todos(), *(plugins or ())])
    merged: dict[str, Any] = {
        "name": RESEARCH_SPECIALIST_NAME,
        "description": RESEARCH_SPECIALIST_DESCRIPTION,
        "instructions": f"{RESEARCH_SPECIALIST_INSTRUCTIONS}{QUICKWIT_PROMPT}{MEMORY_PROTOCOL}",
        "model": model,
        "tools": [*tools, *extra_tools],
        "plugins": merged_plugins,
        "builtin_tools": {
            "*": False,
            "read": True,
            "shell": True,
            "web_fetch": True,
            "programmatic_tool_caller": True,
            "subagent": {"max_depth": 1},
            "write": False,
            "edit": False,
        },
        "builtin_plugins": [],
        "memory": brain_memory(user_id, "research-specialist") if user_id else False,
        "session": False,
        "caching": False,
        "context_manager": context_manager(model),
        "callback_handler": None,
        "load_tools_from_directory": False,
        "sort_tools": True,
        **agent_kwargs,
    }
    merged["background_tasks"] = search_in_background(merged.get("background_tasks"))
    return harness_factory(**merged)

logger = logging.getLogger(__name__)

TABLE = "harness_agents"
_CARD_CONTEXT = "__agent_card__"


class SignInRequired(PermissionError):
    """Stored agents belong to a signed-in Supabase user."""


def owner_uuid(user_id: str) -> str:
    try:
        return str(UUID(user_id))
    except (TypeError, ValueError):
        raise SignInRequired("Sign in to Oubli to save and recall specialist agents (guest sessions cannot store them).") from None


async def harness_table(httpx_client: httpx.AsyncClient | None = None) -> Any:
    """The ``harness_agents`` table on the pooled official async Supabase client (service-role key)."""
    from agent.api.core.provider_clients import get_supabase_service_client

    url, key = os.getenv("SUPABASE_URL", ""), os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not url or not key:
        raise RuntimeError("Stored agents need SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY on the Oubli API host.")
    client = await get_supabase_service_client(url=url, key=key, httpx_client=httpx_client)
    return client.table(TABLE)


def agent_url(agent_id: str) -> str:
    from agent.api.core.a2a_tools import panel_a2a_url

    return f"{panel_a2a_url()}/agents/{agent_id}"


def build_specialist(config: dict[str, Any], owner_id: str, *, connect_mcp: bool = True, model: Any = None,
                     plugins: list[Any] | None = None, **agent_kwargs: Any) -> Any:
    """``create_harness`` from a stored portable config (see the module docstring for what Ron adds).

    ``model`` (a built ``Model``) overrides the config's model; ``plugins`` are added as consumer plugins and
    ``agent_kwargs`` go to ``Agent`` (the Agent Panel passes its session's ``agent_id``, ``session_manager`` and
    ``callback_handler`` here when the user talks to the specialist directly).
    """
    from agent.api.core.a2a_tools import a2a_tools
    from agent.api.core.deep_research_tools import deep_research_tools
    from agent.api.core.connections import connection_clients
    from agent.api.core.mcp_apps import mcp_app_clients
    from agent.api.core.ren_mcp import local_computer_clients
    from agent.api.core.panel_tools import installed_http_request
    from agent.api.core.web_tools import QUICKWIT_PROMPT, hosted_web_clients, search_in_background, web_tools
    from agent.api.core.provider_clients import connected_mcp_clients
    from agent.api.core.next_provider import routed
    from agent.api.core.panel_agent import PROJECT_TOOLS_DIR, PROVIDERS, build_model, context_manager
    from agent.api.core.panel_browser import BROWSERS, browser_client_factory, server_name

    browsers = {server_name(browser): browser for browser in BROWSERS}
    servers = config.get("mcpServers") or {}
    run = {**config, "session": False, "memory": False,
           "mcpServers": {name: value for name, value in servers.items() if name not in browsers} if connect_mcp else {}}
    kwargs = harness_agent_kwargs_from_config(run, base_dir=PROJECT_TOOLS_DIR)
    if QUICKWIT_PROMPT:
        kwargs["instructions"] = f"{kwargs.get('instructions') or ''}{QUICKWIT_PROMPT}"
    if config.get("memory") is not False:
        kwargs["memory"] = brain_memory(owner_id, config["name"])
        kwargs["instructions"] = f"{kwargs.get('instructions') or ''}{MEMORY_PROTOCOL}"
    provider, _, model_id = str(config["model"]).partition("/")
    if model is not None:
        kwargs["model"] = model
    elif provider in PROVIDERS and model_id and not config.get("modelModule"):
        kwargs["model"] = routed(build_model(provider, model_id), provider)  # type: ignore[arg-type]
    clients = [browser_client_factory(browsers[name])() for name in servers if name in browsers] if connect_mcp else []
    existing = list(kwargs.get("tools", []))
    seen_names = {getattr(t, "tool_name", None) for t in existing if getattr(t, "tool_name", None)}
    extra_web = [t for t in [*web_tools(), installed_http_request()] if t.tool_name not in seen_names]
    seen_names.update(t.tool_name for t in extra_web)
    extra_research = [t for t in deep_research_tools(user_id=owner_id) if t.tool_name not in seen_names]
    kwargs["tools"] = [*existing, *clients, *extra_web, *connected_mcp_clients(hosted_web_clients(wait=False)),
                       *extra_research, *a2a_tools(), *context_search_tools(owner_id),
                       *connected_mcp_clients([*connection_clients(owner_id, wait=False), *mcp_app_clients(wait=False),
                                               *local_computer_clients(wait=False)])]
    # Never the harness's "environment" plugin: it reads `pwd` and AGENTS.md from this server's working directory.
    # Convert deprecated harness builtin_plugins=["todos"] to Strands' native Todos() plugin (avoids UserWarning).
    from strands.vended_plugins.todos import Todos

    raw_builtin = list(kwargs.get("builtin_plugins", harness_defaults.DEFAULT_BUILTIN_PLUGINS))
    resolved_plugins = list(kwargs.get("plugins") or [])
    if "todos" in raw_builtin and not any(isinstance(p, Todos) for p in resolved_plugins):
        resolved_plugins.append(Todos())
    kwargs["builtin_plugins"] = [name for name in raw_builtin if name not in ("environment", "todos")]
    if resolved_plugins:
        kwargs["plugins"] = resolved_plugins
    kwargs.setdefault("load_tools_from_directory", False)
    kwargs.setdefault("sort_tools", True)
    if plugins:
        kwargs["plugins"] = [*(kwargs.get("plugins") or []), *plugins]
    kwargs["plugins"] = ensure_pacific_clock(kwargs.get("plugins"))
    if "interventions" in agent_kwargs:
        # The specialist's own interventions, then the caller's (the panel's steering handler).
        configured = kwargs.get("interventions")
        own = [] if configured is None else configured if isinstance(configured, list) else [configured]
        agent_kwargs = {**agent_kwargs, "interventions": [*own, *agent_kwargs["interventions"]]}
    # Where its config leaves the harness's default: a helper starts no helpers, and the context is managed as every agent's is.
    # ``web_search`` isn't named, as naming it raises on a model without its own (``create_harness``, ``builtin_tools``).
    builtin = {name: {"max_depth": 1} if name == "subagent" else True
               for name in harness_defaults.DEFAULT_BUILTIN_TOOLS if name != "web_search"}
    merged: dict[str, Any] = {"callback_handler": None, "builtin_tools": builtin, **kwargs, **agent_kwargs}
    merged["background_tasks"] = search_in_background(merged.get("background_tasks"))
    if merged["context_manager"] == harness_defaults.DEFAULT_CONTEXT_MANAGER:
        merged["context_manager"] = context_manager(merged["model"])
    # use_skill (core/use_skill.py): the harness subagent's copy, rebuilt from the specialist's own arguments.
    from agent.api.core.teaching import agent_skills
    from agent.api.core.use_skill import with_use_skill_from_kwargs
    merged["tools"] = with_use_skill_from_kwargs(harness_factory, merged, agent_skills(owner_id, str(config["name"])))
    agent = harness_factory(**merged)
    # SnapshotSessionManager restores the thread's saved prompt on construction (Agent.load_snapshot); this agent keeps its own.
    agent.system_prompt = merged.get("system_prompt") or build_system_prompt(merged.get("instructions"))
    return agent


def context_search_tools(owner_id: str) -> list[AgentTool]:
    """Read-only ``search_context`` over the owner's Context widget items (Markdown files).

    Native ``MemoryManager`` tools over the same ``FileMemoryStore`` the panel's memory registers; named
    apart from the harness's own ``search_memory`` (its per-agent memory dir).
    """
    from agent.api.core.context_agent import context_store
    from agent.api.core.memory import people_store

    manager = MemoryManager(
        stores=[context_store(owner_id), people_store(owner_id, writable=False)], add_tool_config=False, injection=False,
        search_tool_config={"name": "search_context", "description": (
            "Search the context your user collected for you (pages, articles, highlights, chat threads, "
            "project documents as Markdown, screenshots and recordings by title). Returns full Markdown entries.")},
    )
    return manager.tools


class HarnessA2AHost:
    """ASGI app mounted at ``/a2a/agents``: ``/<id>/...`` -> that stored agent's native ``A2AServer``."""

    def __init__(self, table: Any = None) -> None:
        self._table = table
        self._servers: dict[str, tuple[str, Any, Any]] = {}
        self._lock = asyncio.Lock()

    async def table(self) -> Any:
        return self._table if self._table is not None else await harness_table()

    def invalidate(self, agent_id: str) -> None:
        entry = self._servers.pop(agent_id, None)
        if entry is not None:
            asyncio.get_running_loop().create_task(entry[1].aclose())

    async def _app(self, agent_id: str) -> Any | None:
        from agent.api.core.panel_a2a import create_panel_a2a_server

        if agent_id == RESEARCH_SPECIALIST_ID:
            async with self._lock:
                cached = self._servers.get(RESEARCH_SPECIALIST_ID)
                if cached is not None:
                    return cached[2]

                def builtin_factory(context_id: str) -> Any:
                    return build_research_specialist(connect_mcp=context_id != _CARD_CONTEXT)

                integration = await asyncio.to_thread(
                    create_panel_a2a_server,
                    agent_factory=builtin_factory,
                    http_url=agent_url(RESEARCH_SPECIALIST_ID),
                )
                app = integration.server.to_fastapi_app()
                self._servers[RESEARCH_SPECIALIST_ID] = ("builtin", integration, app)
                logger.info("agent_id=<%s>, name=<%s> | serving built-in specialist over A2A",
                            RESEARCH_SPECIALIST_ID, RESEARCH_SPECIALIST_NAME)
                return app

        rows = (await (await self.table()).select("*").eq("id", agent_id).limit(1).execute()).data
        if not rows:
            return None
        row = rows[0]
        async with self._lock:
            cached = self._servers.get(agent_id)
            if cached is not None and cached[0] == row["updated_at"]:
                return cached[2]
            if cached is not None:
                await cached[1].aclose()

            def factory(context_id: str) -> Any:
                return build_specialist(row["config"], row["owner_id"], connect_mcp=context_id != _CARD_CONTEXT)

            integration = await asyncio.to_thread(create_panel_a2a_server, agent_factory=factory, http_url=agent_url(agent_id))
            app = integration.server.to_fastapi_app()
            self._servers[agent_id] = (row["updated_at"], integration, app)
            logger.info("agent_id=<%s>, name=<%s> | serving stored harness agent over A2A", agent_id, row["name"])
            return app

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            return
        root_path = scope.get("root_path", "")
        agent_id = scope["path"].removeprefix(root_path).lstrip("/").partition("/")[0]
        try:
            app = await self._app(str(UUID(agent_id)))
        except (ValueError, RuntimeError) as error:
            logger.warning("path=<%s>, error=<%s> | stored agent unavailable over A2A", scope["path"], error)
            app = None
        if app is None:
            await send({"type": "http.response.start", "status": 404, "headers": [(b"content-type", b"application/json")]})
            await send({"type": "http.response.body", "body": b'{"error": "Unknown agent"}'})
            return
        await app({**scope, "root_path": f"{root_path}/{agent_id}"}, receive, send)

    async def aclose(self) -> None:
        servers, self._servers = list(self._servers.values()), {}
        await asyncio.gather(*(entry[1].aclose() for entry in servers), return_exceptions=True)


harness_a2a_host = HarnessA2AHost()


def _listing(row: dict[str, Any]) -> dict[str, Any]:
    return {"id": row["id"], "name": row["name"], "description": row.get("description", ""),
            "a2a_url": agent_url(row["id"]), "updated_at": row.get("updated_at"), "config": row.get("config")}


def create_harness_tools(user_id: str, *, table: Any = None, host: HarnessA2AHost | None = None) -> list[AgentTool]:
    """``create_harness`` and ``list_harness_agents`` bound to one signed-in user."""
    host = host or harness_a2a_host

    async def current_table() -> Any:
        return table if table is not None else await harness_table()

    @tool
    async def create_harness(config: dict[str, Any]) -> dict[str, Any]:
        """Create or update (by name) a specialist agent from a Strands harness portable agent config.

        The config is the harness's own agent definition (camelCase JSON; omitted keys take the harness
        defaults): name, description (its A2A agent card), instructions, model ("<provider>/<model>":
        Oubli's providers xai/, mistral/, gemini/, openai/, anthropic/, or a harness
        string such as bedrock/... or google/...; omitted = Oubli's default provider),
        effort, tools (library tools as {"module": "./<path from tool_catalog describe>",
        "export": "<tool name>"}), skills (Agent Skill paths from list_learned_skills), mcpServers
        (user_browser / cloud_browser for Oubli's browser, or {"url": "https://..."} servers),
        builtinTools, builtinPlugins and memory. The specialist is saved to the user's account and
        served over A2A at the returned a2a_url: delegate with call_specialist(agent_id=<id>, message=...)
        now or in any later session (list_harness_agents recalls it).

        Args:
            config: The harness portable agent config.
        """
        owner = owner_uuid(user_id)
        if not config.get("model") and not config.get("modelModule"):
            from agent.api.core.panel_agent import default_selection

            selection = default_selection()
            if selection is None:
                raise ValueError("No model provider is configured; set config.model to '<provider>/<model>'.")
            config = {**config, "model": f"{selection[0]}/{selection[1]}"}
        normalized = define_harness_agent_config(config)
        if not normalized["description"].strip():
            raise ValueError("A specialist needs a description for its A2A agent card.")
        # Built once without MCP connections, so a definition the harness cannot construct is never saved.
        agent = await asyncio.to_thread(build_specialist, normalized, owner, connect_mcp=False)
        try:
            registered = sorted(agent.tool_registry.registry)
        finally:
            await asyncio.to_thread(agent.cleanup)
        rows = (await (await current_table()).upsert(
            {"owner_id": owner, "name": normalized["name"], "description": normalized["description"],
             "config": normalized}, on_conflict="owner_id,name").execute()).data
        host.invalidate(rows[0]["id"])
        logger.info("owner=<%s>, agent_id=<%s>, name=<%s>, tools=<%d> | stored harness agent", owner, rows[0]["id"], normalized["name"], len(registered))
        return {**_listing(rows[0]), "registered_tools": registered}

    @tool
    async def list_harness_agents() -> list[dict[str, Any]]:
        """Recall this user's saved specialist agents (name, description, harness config, a2a_url).

        Delegate to one with call_specialist(agent_id=<id>, message=...).
        """
        rows = (await (await current_table()).select("id,name,description,config,updated_at")
                .eq("owner_id", owner_uuid(user_id)).order("updated_at", desc=True).execute()).data
        return [research_specialist_listing(), *(_listing(row) for row in rows)]

    @tool
    async def call_specialist(agent_id: str, message: str) -> dict[str, Any]:
        """Send a message to one of this user's specialist agents (or the built-in Research Specialist)
        over A2A via Strands' native ``A2AAgent``.

        Args:
            agent_id: Specialist UUID from ``create_harness`` or ``list_harness_agents``.
            message: Task or question to send to the specialist.
        """
        from strands.agent.a2a_agent import A2AAgent
        from agent.api.core.a2a_tools import a2a_enabled

        if not a2a_enabled():
            raise ValueError("A2A is disabled (PANEL_A2A_ENABLED=0)")
        resolved_id = str(UUID(agent_id))
        if resolved_id != RESEARCH_SPECIALIST_ID:
            owner = owner_uuid(user_id)
            rows = (await (await current_table()).select("id").eq("id", resolved_id)
                    .eq("owner_id", owner).limit(1).execute()).data
            if not rows:
                raise ValueError(f"Specialist {resolved_id!r} was not found for this user.")
        result = await A2AAgent(agent_url(resolved_id)).invoke_async(message)
        task_state: str | None = result.state.get("a2a_task_state") if result.state else None
        if task_state and task_state != "completed":
            detail = " ".join(block["text"] for block in result.message["content"] if "text" in block)
            raise RuntimeError(
                f"Specialist {resolved_id!r} did not complete: task state is {task_state!r}. {detail}".rstrip()
            )
        return {"agent_id": resolved_id, "message": result.message}

    return [create_harness, list_harness_agents, call_specialist]


__all__ = [
    "HarnessA2AHost",
    "RESEARCH_SPECIALIST_DESCRIPTION",
    "RESEARCH_SPECIALIST_ID",
    "RESEARCH_SPECIALIST_INSTRUCTIONS",
    "RESEARCH_SPECIALIST_NAME",
    "SignInRequired",
    "agent_url",
    "build_research_specialist",
    "build_specialist",
    "context_search_tools",
    "create_harness_tools",
    "harness_a2a_host",
    "harness_table",
    "owner_uuid",
    "research_specialist_listing",
]
