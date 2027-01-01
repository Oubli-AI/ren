"""Oubli's Build Agent: one strands_harness ``create_harness`` agent per build session (contract: docs/build-agent.md).

**Model.** The session's chosen model at the chosen reasoning level (``panel_agent.build_model``), with no
fallback of its own: a failed call reaches the runtime's respawn, and a refused one its next provider (``next_provider``),
as on every other destination.

**Agent.** ``create_harness`` with the choices ``create_issue_chat_agent`` documents for a multi-tenant host:
the harness's own ``shell``/``read``/``write``/``edit`` (Strands' sandbox-routed file system tools, which take
absolute paths; the prompt names the session's workspace), ``Todos()`` (``todo_write``, the Plan
pane), ``skills=False``, ``memory`` every agent's (``dreaming.agent_memory``: the second brain and this agent's
journal, folder ``build``), ``session=False`` (the runtime's ``SnapshotSessionManager`` arrives in
``agent_kwargs``), ``mcp_servers=None``, ``caching=False`` (pre-built models) and only the runtime's ``interventions`` (its steering handler). The context
modes are the panel composition's (``_context_kwargs``), so every Build thread saved before this module restores. The
tools are those built-ins (the workbench reads ``shell``, ``write`` and ``edit``, ``src/lib/build-insights.ts``) plus
``http_request`` and the web search tools (``core/web_tools.py``) for documentation.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Literal

from strands.types.tools import AgentTool

from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.dreaming import MEMORY_PROTOCOL, brain_memory
from agent.api.core.panel_agent import build_model, compression_threshold

logger = logging.getLogger(__name__)

#: Google's Gemini skills (google-gemini/gemini-skills, Apache-2.0), for the Vibe agent only.
GEMINI_SKILLS = Path(__file__).resolve().parents[2] / "skills" / "gemini"
#: The podcast and round table skills (Deepgram's and LiveKit's own, copied unchanged), for the Vibe agent only.
VIBE_SKILLS = Path(__file__).resolve().parents[2] / "skills" / "vibe"

VIBE_PROMPT = (
    "\nIn Vibe you build games the user can play and make pictures, clips, songs, sounds and voices. A game is a "
    "self-contained index.html at the project root, which the user plays in the Play tab beside this chat. Make its "
    "art, music and sound with vibe_create: what you make is kept in the user's Vibe library and copied into the "
    "project's assets/ folder, so the game loads it from there. To change something already made, call vibe_create "
    "with its id as source and say only what changes. Google's Gemini skills tell you how to prompt Gemini Omni "
    "Flash and Genie 4; read the one you need before you use it."
)


def build_side_model(provider: str, model_id: str, effort: str | None) -> Any:
    """The chosen model, for the goal judge and the summarizer."""
    return build_model(provider, model_id, effort, hosted_tools=False)


def _context_kwargs(context: str, side_model_factory: Any, model: Any = None) -> dict[str, Any]:
    """The panel composition's context modes (``panel_agent.create_panel_agent``), unchanged.

    A Build thread's snapshot stores its conversation manager's state under the manager's class name, and the SDK
    refuses to restore it into another class (``ConversationManager.restore_from_session``: "Invalid conversation
    manager state."), so the Build Agent keeps the managers every existing Build thread was saved with:
    ``SummarizingConversationManager`` for ``auto`` (its summarizer a separate ``Agent``: summarizing through the
    agent itself deadlocks on its invocation lock), ``SlidingWindowConversationManager`` for ``sliding`` and the native
    agentic ``ContextManager`` for ``agentic`` (which ignores a conversation manager).
    """
    from strands.agent.conversation_manager import SlidingWindowConversationManager, SummarizingConversationManager

    if context == "agentic":
        return {"context_manager": "agentic"}
    if context == "sliding":
        return {"context_manager": False, "conversation_manager": SlidingWindowConversationManager()}
    return {"context_manager": False, "conversation_manager": SummarizingConversationManager(
        preserve_recent_messages=4,
        proactive_compression={"compression_threshold": compression_threshold(model)},
    )}


def _background(options: dict[str, Any]) -> Any:
    """On by default with Strands' native ``agentic=['*']`` policy: the model chooses per call, and the ``research_agent``
    always runs in the background; ``False`` when turned off."""
    if not options.get("background", True):
        return False
    from agent.api.core.deep_research_tools import DEEP_RESEARCH_TOOL_NAMES

    return {
        "agentic": ["*"],
        "always": ["research_agent"],
        "wait_for_completion": True,
        "never": ["todo_write", *sorted(DEEP_RESEARCH_TOOL_NAMES)],
    }


def create_build_agent(*, user_id: str, session_id: str, model: Any, side_model_factory: Any, browser: str,
                       options: dict[str, Any] | None = None, plugins: list[Any] | tuple[Any, ...] = (),
                       hooks: list[Any] | tuple[Any, ...] = (), destination: Literal["build", "vibe"] = "build",
                       **agent_kwargs: Any) -> Any:
    """The Build Agent for one session; callers offload this synchronous constructor.

    ``model`` is ``build_model(...)``; ``side_model_factory(name)`` builds the ``"summarizer"``'s and the
    ``"goal-judge"``'s model (``build_side_model``). ``plugins`` are the runtime's consumer plugins (its ``ContextInjector``), ``hooks`` the runtime's hooks
    (registered after construction, as the harness forwards constructor hooks to ``subagent`` children) and
    ``agent_kwargs`` go to ``Agent`` (``agent_id``, ``session_manager``, ``callback_handler``). The ``vibe`` destination
    is the same agent with Vibe's studio (``studio.VibeTools`` on this workspace) and Google's Gemini skills.
    """
    from strands.tools.executors import ConcurrentToolExecutor, SequentialToolExecutor
    from strands.vended_plugins.context_offloader import ContextOffloader
    from strands.vended_plugins.goal import GoalLoop, JudgeConfig
    from strands.vended_plugins.todos import Todos
    from strands_harness import build_system_prompt, create_harness

    from agent.api.core.web_tools import QUICKWIT_PROMPT, hosted_web_clients, web_tools
    from agent.api.core.provider_clients import connected_mcp_clients
    from agent.api.endpoints.library import library_tools
    from agent.api.core.build_workspace import build_agent_prompt, ensure_workspace
    from agent.api.core.deep_research_tools import deep_research_tools
    from agent.api.core.connections import connection_clients
    from agent.api.core.mcp_apps import mcp_app_clients
    from agent.api.core.panel_storage import get_user_session_storage
    from agent.api.core.panel_tools import installed_http_request
    from agent.api.core.threads import ThreadProjection
    from agent.api.core.tool_observation import trace_attributes
    from agent.api.core.teaching import agent_skills
    from agent.api.core.use_skill import with_use_skill
    from strands.vended_plugins.skills import AgentSkills, Skill

    from agent.api.core.studio import VibeTools

    options = dict(options or {})
    context = options.get("context", "auto")
    if context not in ("auto", "agentic", "sliding"):
        raise ValueError("context must be auto, agentic or sliding")
    workspace = ensure_workspace(user_id, session_id)
    storage = get_user_session_storage(user_id)
    consumer_plugins: list[Any] = [*plugins, Todos()]
    context_kwargs = _context_kwargs(context, side_model_factory, model)
    if context != "agentic":
        consumer_plugins.append(ContextOffloader(storage=storage))
    goal = options.get("goal") or ""
    if goal:
        # The panel runtime supports GoalLoop only with preserve_context=True (panel_runtime.py docstring).
        consumer_plugins.append(GoalLoop(goal=goal, judge=JudgeConfig(model=side_model_factory("goal-judge")),
                                         preserve_context=True))
    vibe = destination == "vibe"
    instructions = build_agent_prompt(workspace).strip() + (VIBE_PROMPT if vibe else "") + QUICKWIT_PROMPT + MEMORY_PROTOCOL
    skills = agent_skills(user_id, destination) + (Skill.from_directory(GEMINI_SKILLS) if vibe else [])
    # Vibe's podcast and round table, kept as a finished Squad run whose page plays them and holds the live room.
    made: list[AgentTool] = []
    if vibe:
        from agent.api.core import deep_research, studio
        from agent.api.core.podcast import EPISODE_AUDIO, record_podcast_tool
        from agent.api.core.round_table import TABLE_JSON, prepare_round_table_tool

        skills += Skill.from_directory(VIBE_SKILLS)
        run_id = deep_research.kept_run_id(user_id, session_id)
        made_in = deep_research.artifacts_dir(run_id)
        missing = deep_research.unavailable_outcomes()

        async def saved_podcast(title: str) -> str:
            await deep_research.keep_made(user_id=user_id, session_id=run_id, outcome="podcast", title=title)
            studio.keep(user_id, "podcast", "deepgram", title, title, (made_in / EPISODE_AUDIO).read_bytes(), "audio/mpeg",
                        run=run_id)
            return f"It is in Vibe's Library and plays in Squad, as \"{title}\", where the user can stop it to ask the hosts."

        async def saved_table(title: str) -> str:
            await deep_research.keep_made(user_id=user_id, session_id=run_id, outcome="round_table", title=title)
            studio.keep(user_id, "round_table", "livekit", title, title, (made_in / TABLE_JSON).read_bytes(),
                        "application/json", run=run_id)
            return f"It is in Vibe's Library, and its live room opens in Squad, as \"{title}\", where the user can invite Oubli users."

        made = [
            *([] if "podcast" in missing else [record_podcast_tool(made_in, saved_podcast)]),
            *([] if "round_table" in missing else [prepare_round_table_tool(made_in, saved_table)]),
        ]
    # What the harness subagent and use_skill (core/use_skill.py) rebuild a child from.
    harness: dict[str, Any] = dict(
        model=model,
        caching=False,
        tools=[
            installed_http_request(),
            *web_tools(),
            *connected_mcp_clients(hosted_web_clients(wait=False)),
            *deep_research_tools(user_id=user_id),
            *library_tools(user_id, workspace_session_id=session_id),
            *connected_mcp_clients([*connection_clients(user_id, wait=False), *mcp_app_clients(wait=False)]),
            *(VibeTools(user_id, Path(workspace)).tools if vibe else []),
            *made,
        ],
        plugins=ensure_pacific_clock(consumer_plugins),
        builtin_tools={
            "*": False,
            "shell": True,
            "read": True,
            "write": True,
            "edit": True,
            "programmatic_tool_caller": True,
            "subagent": {"max_depth": 1},
        },
        builtin_plugins=[],
        background_tasks=_background(options),
        session=False,
        skills=AgentSkills(skills=[*skills]),
        interventions=agent_kwargs.pop("interventions", None),
        context_manager=context_kwargs.pop("context_manager"),
    )
    harness["tools"] = with_use_skill(create_harness, harness, skills)
    agent = create_harness(
        **harness,
        instructions=instructions,
        mcp_servers=None,
        memory=brain_memory(user_id, destination),
        name="Oubli Vibe Agent" if vibe else "Oubli Build Agent",
        description="Oubli's Vibe Agent: builds games and makes pictures, clips and music in the session's private workspace"
        if vibe else "Oubli's Build Agent: builds software in the session's private workspace",
        storage=storage,
        tool_executor=SequentialToolExecutor() if options.get("tool_execution") == "sequential" else ConcurrentToolExecutor(),
        checkpointing=bool(options.get("checkpointing", False)),
        trace_attributes=trace_attributes(session_id=session_id, user_id=user_id),
        load_tools_from_directory=False,
        sort_tools=True,
        **context_kwargs,
        **agent_kwargs,
    )
    for hook in (ThreadProjection(user_id=user_id, session_id=session_id, destination=destination, agent="chat",
                                  browser=browser),
                 *hooks):
        agent.hooks.add_hook(hook)
    # SnapshotSessionManager restores the thread's saved prompt on construction (Agent.load_snapshot); this agent keeps its own.
    agent.system_prompt = build_system_prompt(instructions)
    logger.info("user=<%s>, session=<%s>, model=<%s> | build agent built", user_id, session_id, type(model).__name__)
    return agent
