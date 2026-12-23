"""Squad's agents: the lead, which only designs the team, and the agents it designs.

The lead is a ``create_harness`` agent on the panel's runtime, like the Build Agent: the user talks with it, and it
keeps four things: ``graph`` (``core/formation.py``), the ``swarm`` skill, Strands' ``handoff_to_user`` as
``ask_user``, and its memory. Its instructions list every tool, skill and saved specialist it can give an agent. Each
agent of a team is a ``create_harness`` agent too, with ``subagent``, ``use_skill``, the skills and the tools the lead
gave it, or a saved specialist over A2A (``strands.agent.a2a_agent.A2AAgent``).
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
import logging
from pathlib import Path
import sys
from typing import Any, Final, override
from uuid import UUID, uuid4

from strands import Agent, ModelRetryStrategy
from strands.agent.a2a_agent import A2AAgent
from strands.hooks import AfterInvocationEvent, BeforeInvocationEvent, HookProvider, HookRegistry
from strands.models import Model
from strands.session import SnapshotSessionManager
from strands.tools.mcp import MCPClient
from strands.types.exceptions import ContextWindowOverflowException
from strands.types.tools import AgentTool
from strands.vended_plugins.skills import AgentSkills, Skill
from strands.vended_plugins.todos import Todos
from strands.vended_tools import make_handoff_to_user
from strands_harness import BuiltinToolsConfig, build_system_prompt, create_harness

from agent.api.core import deep_research
from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.context_agent import computer_client, register_application_tool
from agent.api.core.deep_research import BUILD_OUTCOMES, VALID_DEPTHS, VALID_OUTCOMES, Outcome, Run
from agent.api.core.dreaming import MEMORY_PROTOCOL, brain_memory
from agent.api.core.formation import SavedTeam, Step, make_graph_tool
from agent.api.core.panel_storage import get_user_session_storage
from agent.api.core.panel_tools import installed_http_request
from agent.api.core.podcast import record_podcast_tool
from agent.api.core.provider_clients import mcp_client_connected
from agent.api.core.ren_mcp import local_computer_clients, local_prompt_section
from agent.api.core.render_ui_tool import render_workflow
from agent.api.core.round_table import prepare_round_table_tool
from agent.api.core.web_tools import QUICKWIT_PROMPT, hosted_web_clients, web_tools

logger = logging.getLogger(__name__)

#: The lead's own skills, which teach it to design: `swarm`.
LEAD_SKILLS_DIR: Final[Path] = Path(__file__).resolve().parents[2] / "skills" / "squad"

#: The lead's instructions, as Tim approved them (2026-12-23), with the `graph` tool and the swarm skill he asked for.
LEAD_INSTRUCTIONS: Final[str] = """You are Squad's lead. You design the team that does the work. You never do the work yourself.

Talk with the user. Ask when the answer would change the team. Otherwise, design it.

Design one formation that goes all the way from the request to every output the user chose. Give each output its own agent, or its own nested team, whose job is to make that output and save it finished. Do not stop at research and leave the rest for later.

Build it with one call to `graph`. Each step is an agent, or a graph, workflow or swarm of its own, nested as deep as the work needs.

Choose the shape from the work:
- Workflow: a regulated or strict process, where every step must happen in a set order, be checked and leave a record.
- Graph: the order is known, and some steps can run side by side. Connect every step that needs another step's result.
- Swarm: specialists need to pass work back and forth, and the order isn't known ahead. Load the swarm skill before you design one.
- Nested team: a step is a team's job of its own.
- Condition or loop: a result decides what happens next, or work goes back until a check passes.

Use the smallest team that does the job well. A row of agents with no connections is right only when no agent needs another's result and nothing has to be combined or checked.

Good research answers the question with evidence that holds up. It is not measured by length. Let each agent decide when it has enough. Where weak evidence would harm the result, place a quality check after the research. It compares the evidence with the question, passes it, or sends back only what is missing.

For each agent, choose a skill when one covers the job. Give it only the tools its job needs.

Write each system prompt as an expert in that field would: who the agent is, what it is responsible for, the method and standards of the field, what to avoid, when to hand off and to whom, how to check its own work, and how it knows it is done.

Write each user prompt as the assignment: the goal, the facts it needs, what it receives from earlier steps, the exact result to produce and where to save it.

When the formation finishes, check that every chosen output exists and answers the request. If something is missing, form a team for that part. Then tell the user what was made."""

#: The harness's built-in tools a lead can give an agent.
BUILTINS: Final[dict[str, str]] = {
    "shell": "Run commands and scripts in the workspace.",
    "read": "Read a file.",
    "write": "Write a file.",
    "edit": "Change part of a file.",
    "programmatic_tool_caller": "Call its other tools from Python, for many calls or large results.",
}
#: The ones an agent that makes an output, or follows a skill with scripts, always has.
FILE_TOOLS: Final[frozenset[str]] = frozenset({"shell", "read", "write", "edit"})
OUTCOME_NAMES: Final[dict[Outcome, str]] = {
    "report": "a report, as a Document",
    "deck": "a slide deck",
    "datagrid": "a spreadsheet",
    "web_app": "a web app",
    "website": "a website",
    "mobile_app": "an Android app",
    "podcast": "a podcast episode",
    "round_table": "a live round table",
}


class AnyModelFailure(ModelRetryStrategy):
    """The SDK's own waits and tries for any failed model call, not only a throttled one (``is_retryable`` is the
    documented way to widen it): without it one agent's failure stops the whole graph. A full context window is the conversation
    manager's to reduce. The lead has the runtime's restart instead (``SessionRun._respawn``)."""

    @override
    def is_retryable(self, exception: Exception) -> bool:
        return not isinstance(exception, ContextWindowOverflowException)


def _clients(user_id: str, *, wait: bool) -> list[MCPClient]:
    from agent.api.core.connections import connection_clients
    from agent.api.core.mcp_apps import mcp_app_clients

    clients = [*hosted_web_clients(wait=wait), *connection_clients(user_id, wait=wait), *mcp_app_clients(wait=wait),
               *local_computer_clients(wait=wait)]
    return clients if wait else [client for client in clients if mcp_client_connected(client)]


def _tools(clients: Sequence[MCPClient]) -> dict[str, AgentTool]:
    """The tools a lead can give an agent, by name. Each client keeps its own loaded (``ToolProvider.load_tools``)."""
    async def loaded() -> list[AgentTool]:
        return [tool for client in clients for tool in await client.load_tools()]

    named: list[AgentTool] = [
        *web_tools(), installed_http_request(), render_workflow,
        make_handoff_to_user(name="ask_user"), *asyncio.run(loaded()),
    ]
    return {tool.tool_name: tool for tool in named}


def _summary(description: str) -> str:
    return description.strip().partition("\n")[0]


async def saved_specialists(user_id: str) -> dict[str, str]:
    """The user's saved specialists, by id: name and description."""
    from agent.api.core.a2a_tools import a2a_enabled
    from agent.api.core.harness_agents import (
        RESEARCH_SPECIALIST_DESCRIPTION, RESEARCH_SPECIALIST_ID, RESEARCH_SPECIALIST_NAME, harness_table)

    if not a2a_enabled():
        return {}
    found = {RESEARCH_SPECIALIST_ID: f"{RESEARCH_SPECIALIST_NAME}. {RESEARCH_SPECIALIST_DESCRIPTION}"}
    try:
        owner = str(UUID(user_id))
        rows = (await (await harness_table()).select("id,name,description").eq("owner_id", owner).execute()).data
    except ValueError:
        return found
    except Exception:
        logger.warning("user=<%s> | saved specialists not read; the lead has the built-in one", user_id, exc_info=True)
        return found
    return found | {str(row["id"]): f"{row['name']}. {row['description']}" for row in rows}


class SquadCrew:
    """What one team's agents are made from: every tool and skill, held open until the team is done."""

    def __init__(self, run: Run, model: Model, skills: list[Skill], specialists: dict[str, str],
                 interventions: list[Any]) -> None:
        self._run, self._model, self._interventions = run, model, interventions
        self._user_id = run.meta["user_id"]
        self._skills = {skill.name: skill for skill in skills}
        self._specialists = specialists
        self._id = f"squad-{uuid4().hex}"
        self._held = _clients(self._user_id, wait=True)
        computer = computer_client()
        self._computer = [computer] if computer is not None else []
        # A pooled client can be replaced while the team works; it stays open for the agents that have its tools.
        for client in [*self._held, *self._computer]:
            client.add_consumer(self._id)
        self._tools = _tools(self._held)

    def close(self) -> None:
        for client in [*self._held, *self._computer]:
            client.remove_consumer(self._id)

    def problem(self, steps: list[Step]) -> str | None:
        available = deep_research.available_outcomes()
        for step in steps:
            unknown = [name for name in step.tools if name not in self._tools and name not in BUILTINS]
            if unknown:
                return f"{step.name} has tools that don't exist: {', '.join(unknown)}."
            if step.skill and step.skill not in self._skills:
                return f"{step.name} has a skill that doesn't exist: {step.skill}."
            if step.specialist and step.specialist not in self._specialists:
                return f"{step.name} has a specialist that doesn't exist: {step.specialist}."
            if step.makes and step.makes not in available:
                return f"{step.name} makes {step.makes}, which is not one of {', '.join(available)}."
        makes = {step.makes for step in steps}
        left = [outcome for outcome in deep_research.missing_outcomes(self._run) if outcome not in makes]
        # The first team goes all the way to every output; a later one makes what is missing or changes.
        if left and not self._run.events:
            return f"No step makes {', '.join(left)}. Give each output its own step, with `makes`."
        return None

    def build(self, step: Step) -> Agent | A2AAgent:
        from agent.api.core.build_agent import _context_kwargs
        from agent.api.core.use_skill import knowledge_base, with_use_skill

        if step.specialist:
            from agent.api.core.harness_agents import agent_url

            return A2AAgent(agent_url(step.specialist), name=step.name, description=step.description)
        outcome: Outcome | None = next((name for name in VALID_OUTCOMES if name == step.makes), None)
        skill = self._skills[step.skill] if step.skill else None
        tools: list[AgentTool | MCPClient] = [self._tools[name] for name in dict.fromkeys(step.tools)
                                              if name in self._tools]
        chosen = {name for name in step.tools if name in BUILTINS}
        parts = [skill.instructions or "" if skill is not None else "", step.system_prompt]
        if outcome is not None or skill is not None:
            chosen |= FILE_TOOLS
        if outcome is not None:
            deep_research.add_outcome(self._run, outcome)
            parts.append("## What you make\n" + deep_research.outcome_note(outcome, self._user_id, self._run.meta["outcomes"]))
            tools += self._outcome_tools(outcome, step.tools)
        workspace = deep_research.artifacts_dir(self._run.meta["session_id"]).resolve()
        parts.append(f"## Workspace\nEvery file of this run is in {workspace}. Save files there, under absolute paths.\n"
                     f"- Python: {sys.executable}")
        instructions = "\n\n".join(part for part in parts if part)
        if any(name.startswith("local_") for name in step.tools):
            instructions += local_prompt_section(staged=False)
        if any(name.startswith("quickwit_") for name in step.tools):
            instructions += QUICKWIT_PROMPT
        builtin: BuiltinToolsConfig = {
            "*": False, "subagent": True, "shell": "shell" in chosen, "read": "read" in chosen,
            "write": "write" in chosen, "edit": "edit" in chosen,
            "programmatic_tool_caller": {"timeout": None} if "programmatic_tool_caller" in chosen else False,
        }
        harness: dict[str, Any] = {
            "model": self._model, "tools": tools, "builtin_tools": builtin, "builtin_plugins": [],
            "skills": AgentSkills(skills=[*self._skills.values()]), "plugins": ensure_pacific_clock([Todos()]),
            "caching": False,
            # The team's agents share the lead's handlers, so the user can message any of them.
            "interventions": self._interventions,
            # A tool streams to the page only in the foreground (``ToolExecutor._execute_background``).
            "background_tasks": False,
            "load_tools_from_directory": False, "sort_tools": True, "callback_handler": None,
            "retry_strategy": AnyModelFailure(),
        }
        harness["tools"] = with_use_skill(create_harness, harness, self._skills.values())
        references = knowledge_base(skill) if skill is not None else None
        return create_harness(
            **harness, name=step.name, description=step.description, instructions=instructions, session=False,
            memory={"stores": [references]} if references is not None else False,
            **_context_kwargs("auto", lambda _role: self._model, self._model),
        )

    def _outcome_tools(self, outcome: Outcome, given: list[str]) -> list[AgentTool | MCPClient]:
        """The tools that make one output."""
        workspace = deep_research.artifacts_dir(self._run.meta["session_id"]).resolve()
        if outcome == "podcast":
            return [record_podcast_tool(workspace)]
        if outcome == "round_table":
            return [prepare_round_table_tool(workspace)]
        if outcome in BUILD_OUTCOMES:
            return [*self._computer, register_application_tool(
                self._user_id, lambda application: deep_research.keep_application(self._run, outcome, application))]
        return [render_workflow] if outcome in ("report", "deck") and render_workflow.tool_name not in given else []


class RunStatusHook(HookProvider):
    """Keeps the run's status in step with its lead's turns."""

    def __init__(self, run: Run) -> None:
        self._run = run

    @override
    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(BeforeInvocationEvent, self._started)
        registry.add_callback(AfterInvocationEvent, self._stopped)

    async def _started(self, event: BeforeInvocationEvent) -> None:
        deep_research.lead_started(self._run)

    async def _stopped(self, event: AfterInvocationEvent) -> None:
        await deep_research.lead_stopped(self._run, event.result)


def lead_instructions(run: Run, tools: dict[str, str], skills: list[Skill], specialists: dict[str, str]) -> str:
    """The approved instructions, then this run: its outputs, depth and workspace, and all a lead can give an agent."""
    outputs = "\n".join(f"- {outcome}: {OUTCOME_NAMES[outcome]}" for outcome in run.meta["outcomes"])
    listed = "\n".join(f"- {name}: {description}" for name, description in tools.items())
    parts = [
        LEAD_INSTRUCTIONS,
        f"## This run\nThe outputs the user chose, each named in `makes` by the step that makes it:\n{outputs}\n\n"
        f"Research depth: {run.meta['depth']}, on the scale {', '.join(VALID_DEPTHS)}. It says how far to go; it is not "
        f"a quota.\n\nWorkspace: {deep_research.artifacts_dir(run.meta['session_id']).resolve()}. Every agent works in it.",
        f"## Tools you can give an agent\nEvery agent already has subagent, use_skill and the skills. The step that makes "
        f"an output already has that output's own tools.\n{listed}",
        "## Skills you can give an agent\n" + "\n".join(f"- {skill.name}: {skill.description}" for skill in skills),
    ]
    if specialists:
        parts.append("## Saved specialists\n" + "\n".join(f"- {ident}: {about}" for ident, about in specialists.items()))
    if run.team is not None:
        parts.append("## Unfinished team\nA team of this run was stopped before it finished. To continue it where it "
                     "stopped, call `graph` without a design.")
    return "\n\n".join(parts) + MEMORY_PROTOCOL


def create_squad_lead(run: Run, *, model: Model, specialists: dict[str, str], hooks: Sequence[HookProvider] = (),
                      plugins: Sequence[Any] = (), interventions: Sequence[Any] = (), **agent_kwargs: Any) -> Agent:
    """The run's lead; callers offload this synchronous constructor. ``plugins``, ``interventions``, ``hooks`` and
    ``agent_kwargs`` are the panel runtime's."""
    from agent.api.core.build_agent import _context_kwargs
    from agent.api.core.teaching import agent_skills

    user_id, session_id = run.meta["user_id"], run.meta["session_id"]
    workspace = deep_research.artifacts_dir(session_id).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    storage = get_user_session_storage(user_id)
    skills = agent_skills(user_id, "deep-research")

    async def save_team(team: SavedTeam | None) -> None:
        await deep_research.save_team(run, team)

    def finished() -> str:
        missing = deep_research.missing_outcomes(run)
        done = [outcome for outcome in run.meta["outcomes"] if outcome not in missing]
        return f"Made: {', '.join(done) or 'nothing yet'}. Not made yet: {', '.join(missing) or 'nothing'}."

    graph = make_graph_tool(
        crew=lambda: SquadCrew(run, model, skills, specialists, [*interventions]),
        # Its own session beside the lead's: each formation of a team saves there under its own id.
        session=lambda: SnapshotSessionManager(f"{session_id}-team", storage=storage),
        load=lambda: run.team,
        save=save_team,
        records=Path(workspace) / "records",
        record=lambda team_id, event: deep_research.record_event(run, team_id, event),
        finished=finished,
    )
    # What is connected now: a conversation never waits for a tool server. A team's agents get every tool.
    tools = BUILTINS | {name: _summary(tool.tool_spec["description"])
                        for name, tool in _tools(_clients(user_id, wait=False)).items()}
    instructions = lead_instructions(run, tools, skills, specialists)
    agent = create_harness(
        name="squad", description="Squad's lead: designs the team that does the work", model=model,
        instructions=instructions, tools=[graph, make_handoff_to_user(name="ask_user")],
        builtin_tools={"*": False}, builtin_plugins=[], skills=[str(LEAD_SKILLS_DIR)],
        plugins=ensure_pacific_clock([*plugins]),
        memory=brain_memory(user_id, "deep-research"), interventions=[*interventions], session=False,
        mcp_servers=None, caching=False, background_tasks=False, load_tools_from_directory=False, sort_tools=True,
        **_context_kwargs("auto", lambda _role: model, model), **agent_kwargs,
    )
    for hook in (RunStatusHook(run), *hooks):
        agent.hooks.add_hook(hook)
    # SnapshotSessionManager restores the saved prompt on construction (Agent.load_snapshot); this run's is current.
    agent.system_prompt = build_system_prompt(instructions)
    return agent
