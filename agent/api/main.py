import asyncio
import os
import sys
from pathlib import Path
from contextlib import asynccontextmanager, nullcontext

_project_root = str(Path(__file__).resolve().parent.parent.parent)
if _project_root not in sys.path:
    sys.path.append(_project_root)

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastmcp import Client
from fastmcp.server.providers.proxy import FastMCPProxy
from strands.telemetry import StrandsTelemetry

from agent.api.core import public_tunnel
from agent.api.core.config import CORS_ORIGINS, GLOBE_MCP_URL, RON_MEMORY_DREAMING, SESSION_STORAGE_DIR
from agent.api.core.dreaming import MEMORY_PROTOCOL, agent_memory, run_dreams
from agent.api.core.panel_storage import flush_panel_storage, get_panel_storage
from agent.api.core.provider_clients import (
    close_all_clients, connected_mcp_clients, init_provider_clients, open_mcp_clients,
)
from agent.api.core.server_pass import require_pass
from agent.api.core.tool_observation import setup_evals_exporter
from agent.api.endpoints import chat
from agent.api.endpoints import articles
from agent.api.endpoints import attachments as attachment_endpoints
from agent.api.endpoints import projects
from agent.api.endpoints import discover
from agent.api.endpoints import search
from agent.api.endpoints import bidi
from agent.api.endpoints import vibe
from agent.api.endpoints import elevenlabs_agents
from agent.api.endpoints import memory
from agent.api.endpoints import teaching, teaching_observe
from agent.api.endpoints import tool_repairs
from agent.api.endpoints import pages as page_endpoints
from agent.api.endpoints import music
from agent.api.endpoints import context as context_endpoints
from agent.api.endpoints import library as library_endpoints
from agent.api.endpoints import build as build_endpoints
from agent.api.endpoints import deep_research as deep_research_endpoints
from agent.api.endpoints import mcp_apps as mcp_apps_endpoints
from agent.api.core.harness_agents import harness_a2a_host
from agent.api.core import ren_mcp
from agent.api.core.teaching import get_teaching_service, mcp_app as skills_mcp_app


@asynccontextmanager
async def lifespan(app: FastAPI):
    import logging
    logging.basicConfig(level=logging.INFO)
    # Strands' own tracing (strandsagents.com/docs/user-guide/sdk/observability-evaluation/traces): every agent's spans
    # go through OpenTelemetry's batch processor, on its own thread, to the OTLP endpoint the host sets. Set up first,
    # so it is the one global tracer provider that the evals exporter below joins.
    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        StrandsTelemetry().setup_otlp_exporter()
    SESSION_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    await init_provider_clients()
    # Storage is the authority: a misconfigured HF bucket/token fails here, at boot,
    # instead of on the first chat request (never a silent in-memory fallback).
    await asyncio.to_thread(get_panel_storage)
    # RON_TOOL_OBSERVATION=1: retain spans in memory (strands_evals) for tool diagnosis.
    setup_evals_exporter()
    # Only the single authoritative server (RON_MEMORY_DREAMING=1) runs the background dreamer.
    dreams = asyncio.create_task(run_dreams()) if RON_MEMORY_DREAMING else None
    manager = chat.create_runtime_manager()
    from agent.api.core import deep_research
    from agent.api.core.deep_research_tools import deep_research_tools
    from agent.api.core.issue_agents import IssueAgentRuntime

    app.state.issue_agents = IssueAgentRuntime()
    app.state.panel_runtime = manager
    deep_research.bind_runtime(manager)
    app.state.panel_a2a = None
    # Per-user tool repair (CAT-50/51): a tool failure makes RepairService run the create_harness fixer in this
    # process (Agent.stream_async). The live objects are handed over here, never re-imported.
    from agent.api.core.tool_repair import RepairService
    from agent.api.endpoints.tool_repairs import reload_live_sessions

    repairs = RepairService(reload_live_sessions=lambda *args: reload_live_sessions(manager, *args))
    repairs.bind_emitter(chat.repair_emitter(manager))
    repairs.bind_steering(manager.user_steering)
    app.state.tool_repairs = repairs
    chat.bind_repair_service(repairs)
    # Saved specialists run at the cadence their owner picked, and a spreadsheet's scheduled bots at theirs, each run a
    # panel session on this runtime (core/agent_schedules.py, core/grid_bots.py); the Context widget shows finished
    # runs as notifications.
    from agent.api.core.agent_schedules import AgentScheduler, bind_scheduler
    from agent.api.core.config import AGENT_SCHEDULE_TICK_SECONDS, AGENT_SCHEDULES_ENABLED
    from agent.api.core.context_agent import check_phone
    from agent.api.core.grid_bots import start_due

    # check_phone: the server reads the phone through the hub and wakes the Context Agent when it has news.
    schedules = AgentScheduler(manager, tick=AGENT_SCHEDULE_TICK_SECONDS, enabled=AGENT_SCHEDULES_ENABLED,
                               also_due=(start_due, check_phone))
    app.state.agent_scheduler = schedules
    bind_scheduler(schedules)
    # Every shared tool server connects now, so no conversation or call waits for one.
    await asyncio.to_thread(open_mcp_clients)
    # A call's and a voice chat's tools load their modules on first use (about 18 s); loading them here, before the
    # server takes a request, keeps that out of every call and conversation.
    await bidi.warm_live()
    # The same for a chat's agent: a chat's agent is built as the chat opens, and this keeps the first one quick too.
    try:
        await chat.warm_chat()
    except Exception:
        logging.getLogger(__name__).warning("Loading the chat agent's code at start failed", exc_info=True)
    schedules.start()
    mounted_routes = []
    try:
        from agent.api.core.a2a_tools import a2a_enabled, panel_a2a_url

        if a2a_enabled():
            from agent.api.core.panel_agent import build_model, default_selection
            from agent.api.core.panel_tools import build_core_tools
            from agent.api.core.web_tools import QUICKWIT_PROMPT, hosted_web_clients
            from agent.api.core.panel_a2a import create_a2a_agent_factory, create_panel_a2a_server, mount_panel_a2a

            selection = default_selection()
            previous = list(app.routes)
            try:
                if selection is None:
                    logging.getLogger(__name__).warning("A2A: no provider configured; the panel A2A server is unavailable")
                else:
                    provider, model_id = selection
                    factory = create_a2a_agent_factory(
                        model_factory=lambda _: build_model(provider, model_id),
                        # Native A2AServer constructs a metadata agent for its card.
                        # Actual contexts each own a fresh core tool set.
                        tools_factory=lambda context: [] if context == "__agent_card__" else [
                            *build_core_tools(chat.PROJECT_TOOLS_DIR),
                            *connected_mcp_clients(hosted_web_clients(wait=False)),
                            *deep_research_tools(user_id="default"),
                        ],
                        name="Oubli", description="Oubli browser agent with core tools",
                        system_prompt=chat.AGENT_SYSTEM_PROMPT + QUICKWIT_PROMPT + MEMORY_PROTOCOL,
                        memory=lambda: agent_memory("default", "ren-a2a"),
                    )
                    integration = await asyncio.to_thread(
                        create_panel_a2a_server, agent_factory=factory, http_url=panel_a2a_url(),
                    )
                    app.state.panel_a2a = integration
                    mount_panel_a2a(app, integration, enabled=True)
            finally:
                mounted_routes = [route for route in app.routes if route not in previous]
        # Opt-in (RON_NGROK=1); only allow-listed webhook paths are reachable.
        app.state.public_url = await public_tunnel.start()
        async with skills_mcp_app.lifespan(app), ren_mcp_app.lifespan(app), memory_mcp_app.lifespan(app), search_mcp_app.lifespan(app), connections_mcp_app.lifespan(app), globe_mcp_app.lifespan(app) if globe_mcp_app is not None else nullcontext():
            # Joined to Oubli's hub (REN_HUB_URL), Oubli desktop serves its MCP server there too, so the phone and the
            # agents outside this machine can reach it.
            hub = ren_mcp.hub_url() if os.getenv("REN_HUB_ATTACH", "1") != "0" else None
            link = asyncio.create_task(ren_mcp.attach_to_hub(ren_mcp_server, hub, os.getenv("REN_HUB_TOKEN", ""))) if hub else None
            try:
                yield
            finally:
                if link is not None:
                    link.cancel()
                    await asyncio.gather(link, return_exceptions=True)
    finally:
        try:
            if dreams is not None:
                dreams.cancel()
            from agent.api.core.articles import close_article_browser

            await close_article_browser()
            await get_teaching_service().shutdown()
            await public_tunnel.stop()
            await deep_research.shutdown()
            await app.state.issue_agents.shutdown()
            await repairs.shutdown()
            # Before the runtime: a run still active is kept in its journal and continues on the next start.
            await schedules.shutdown()
            await manager.shutdown()
            from agent.api.core.threads import flush_all_projections

            await flush_all_projections()
            await flush_panel_storage()
        finally:
            chat.bind_repair_service(None)
            try:
                if app.state.panel_a2a is not None:
                    await app.state.panel_a2a.aclose()
                await harness_a2a_host.aclose()
            finally:
                for route in mounted_routes:
                    app.routes.remove(route)
                app.state.panel_runtime = None
                deep_research.bind_runtime(None)
                app.state.panel_a2a = None
                from agent.api.core.provider_clients import close_mcp_clients

                await asyncio.to_thread(close_mcp_clients)
                await close_all_clients()


# Oubli checks its pass itself on every route and WebSocket (core/server_pass.py).
app = FastAPI(title="Ron Browser API", version="4.0.0", lifespan=lifespan, dependencies=[Depends(require_pass)])

# The electron-vite renderer port drifts (5173 -> 5174 -> ...) whenever a stale
# dev server holds the default, which made POST /chat preflights fail with
# "Disallowed CORS origin" while simple GETs still succeeded. Match any
# localhost port so the origin cannot go stale again.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"(http://(localhost|127\.0\.0\.1)(:\d+)?|ron-app://shell)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, tags=["chat"])
app.include_router(articles.router, tags=["articles"])
app.include_router(attachment_endpoints.router, tags=["attachments"])
app.include_router(projects.router, tags=["projects"])
app.include_router(discover.router, tags=["discover"])
app.include_router(search.router, tags=["search"])
app.include_router(bidi.router, tags=["bidi"])
app.include_router(vibe.router, tags=["vibe"])
app.include_router(elevenlabs_agents.router, tags=["elevenlabs"])
app.include_router(memory.router, tags=["memory"])
app.include_router(teaching.router, tags=["teaching"])
app.include_router(teaching_observe.router, tags=["teaching"])
app.include_router(tool_repairs.router, tags=["tool-repairs"])
# Long pages the browser tools read, kept on Oubli's hub for the agents; loopback-only.
app.include_router(page_endpoints.router, tags=["pages"])
app.include_router(music.router, tags=["music"])
app.include_router(context_endpoints.router, tags=["context"])
app.include_router(library_endpoints.router, tags=["library"])
# Build Agent workbench (files, git, preview of the Build destination's workspace); loopback-only.
app.include_router(build_endpoints.router, tags=["build"])
# Deep Research formation status, background runs, and SSE stream; loopback-only.
app.include_router(deep_research_endpoints.router, tags=["deep-research"])
# MCP Apps host proxy (ui:// resource reads + iframe tool calls); loopback-only.
app.include_router(mcp_apps_endpoints.router, tags=["mcp-apps"])
app.mount("/skills/mcp", skills_mcp_app)
# Oubli desktop as an MCP server: its browser and its agent (core/ren_mcp.py); loopback-only like the rest of the API.
ren_mcp_server = ren_mcp.create_ren_mcp(app)
ren_mcp_app = ren_mcp_server.http_app(path="/")
app.mount("/mcp", ren_mcp_app)
# The second brain for agents outside this process: OpenCode and Oubli mobile's ElevenLabs agents (core/memory_mcp.py).
from agent.api.core import memory_mcp  # noqa: E402
memory_mcp_app = memory_mcp.server.http_app(path="/")
app.mount("/memory/mcp", memory_mcp_app)
# Every agent's web search, for the ElevenLabs agents (core/web_tools.py).
from agent.api.core.web_tools import search_mcp  # noqa: E402
search_mcp_app = search_mcp.http_app(path="/")
app.mount("/search/mcp", search_mcp_app)
# The user's own developer accounts for every agent, and signing in to them from the phone (core/connections.py).
from agent.api.core import connections  # noqa: E402
connections_mcp_app = connections.server.http_app(path="/")
app.mount("/connections/mcp", connections_mcp_app)
# God's Eye View's own MCP server, which answers only its own machine, for Oubli's pages and the ElevenLabs agents: FastMCP's
# own proxy (https://gofastmcp.com/servers/providers/proxy), stateless with JSON answers as that server's own transport is.
# Its client is a plain one because create_proxy's sends the caller's headers on, and the globe refuses Caddy's.
globe_mcp_app = FastMCPProxy(client_factory=lambda: Client(GLOBE_MCP_URL), name="globe").http_app(path="/mcp", stateless_http=True, json_response=True) if GLOBE_MCP_URL else None
if globe_mcp_app is not None:
    app.mount("/globe", globe_mcp_app)
app.include_router(connections.router, tags=["connections"])
# Stored harness specialists over native A2A (<PANEL_A2A_URL>/agents/<id>). Mounted before the
# lifespan's /a2a mount so this prefix wins; loopback-only like /a2a (never on the ngrok allowlist).
from agent.api.core.a2a_tools import a2a_enabled as _a2a_enabled  # noqa: E402
if _a2a_enabled():
    app.mount("/a2a/agents", harness_a2a_host)


@app.get("/health")
async def health_check():
    from datetime import datetime, timezone
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/config")
async def get_config():
    from agent.api.core.panel_agent import NATIVE_PROVIDER_CAPABILITIES, chat_providers, configured_providers, provider_api_key

    ready = configured_providers()
    return {
        "features": {
            "chat": bool(ready),
            "sessions": True,
            "event_replay": True,
            "steering": True,
            "cancellation": True,
            "checkpointing": True,
            "interrupts": True,
            "background_tasks": True,
            "goal_loop": True,
            "context_management": ["auto", "agentic", "sliding"],
            "tool_execution": ["concurrent", "sequential"],
            "a2a": getattr(app.state, "panel_a2a", None) is not None,
        },
        # Key presence for the providers offered to chat; one outside RON_CHAT_PROVIDERS is absent, so the picker hides it.
        "providers": {provider: bool(provider_api_key(provider)) for provider in chat_providers()},
        "provider_capabilities": NATIVE_PROVIDER_CAPABILITIES,
        "runtime": {"sdk": "strands", "session_settings_immutable": True, "server_owned_tasks": True},
    }


def run() -> None:
    """Serve the API on API_HOST/API_PORT (defaults 0.0.0.0:8765; systemd pins 127.0.0.1)."""
    import uvicorn

    from agent.api.core.config import API_HOST, API_PORT

    # Listening before the lifespan runs lets the tool connections it opens to this server's own MCP endpoints
    # (/mcp) queue until it serves, instead of being refused.
    server = uvicorn.Server(uvicorn.Config(app, host=API_HOST, port=API_PORT))
    socket = server.config.bind_socket()
    socket.listen(server.config.backlog)
    try:
        server.run(sockets=[socket])
    except KeyboardInterrupt:
        return
    if not server.started:
        raise SystemExit(3)


if __name__ == "__main__":
    run()
