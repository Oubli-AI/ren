"""Squad's agents: the lead, which only designs the team, and the agents it designs.

The lead is a ``create_harness`` agent on the panel's runtime, like the Build Agent: the user talks with it, and it
keeps ``graph`` and ``swarm`` (``core/formation.py``) with a skill for each, ``tool_catalog``, which shows it every tool
it can give an agent, Strands' ``handoff_to_user`` as ``ask_user``, and its memory. Each agent of a team is a
``create_harness`` agent too, or a saved specialist over A2A (``strands.agent.a2a_agent.A2AAgent``). It has Strands'
``subagent`` on Grok with xAI's own tools, for research, and ``python_repl``, which runs Python here, and otherwise the tools the lead
chose for its role; never a tool that starts a team.
"""

from __future__ import annotations

import asyncio
from collections.abc import Container, Sequence
import json
import logging
from dataclasses import replace
from pathlib import Path
import sys
from typing import Any, Final, override
from uuid import UUID, uuid4

from strands import Agent, ModelRetryStrategy, tool
from strands.agent.a2a_agent import A2AAgent
from strands.hooks import AfterInvocationEvent, BeforeInvocationEvent, HookProvider, HookRegistry
from strands.models import Model
from strands.multiagent import Fixed
from strands.session import SnapshotSessionManager
from strands.tools.mcp import MCPClient
from strands.types.exceptions import ContextWindowOverflowException
from strands.types.tools import AgentTool
from strands.vended_plugins.skills import AgentSkills, Skill
from strands.vended_plugins.todos import Todos
from strands.vended_tools import make_handoff_to_user, python_repl
from strands.vended_tools.subagent import make_subagent
from strands.vended_tools.subagent.types import GENERALIST
from strands_harness import BuiltinToolsConfig, build_system_prompt, create_harness

from agent.api.core import deep_research
from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.config import RON_SEARCH_AGENT_MODEL
from agent.api.core.context_agent import computer_client, register_application_tool
from agent.api.core.deep_research import BUILD_OUTCOMES, VALID_DEPTHS, VALID_OUTCOMES, Outcome, Run
from agent.api.core.dreaming import MEMORY_PROTOCOL, brain_memory
from agent.api.core.document_skills import _library_tools
from agent.api.core.formation import SavedTeam, Step, make_team_tools
from agent.api.core.music_generation import music_generation_tools
from agent.api.core.panel_agent import PROJECT_TOOLS_DIR, build_model, xai_reasoning_efforts
from agent.api.core.panel_browser import default_browser, live_browser_client
from agent.api.core.panel_storage import get_user_session_storage
from agent.api.core.panel_tools import UNFUNDED_TOOL_NAMES, installed_http_request, load_library_tool
from agent.api.core.podcast import record_podcast_tool
from agent.api.core.provider_clients import mcp_client_connected
from agent.api.core.ren_mcp import local_computer_clients, local_prompt_section
from agent.api.core.render_ui_tool import render_workflow
from agent.api.core.round_table import prepare_round_table_tool
from agent.api.core.studio import VibeTools
from agent.api.core.tool_repair import active_revision_file
from agent.api.core.web_tools import QUICKWIT_PROMPT, hosted_web_clients

logger = logging.getLogger(__name__)

#: The lead's own skills, which teach it to design: `graph` and `swarm`.
LEAD_SKILLS_DIR: Final[Path] = Path(__file__).resolve().parents[2] / "skills" / "squad"

#: The lead's instructions, in Tim's review since 2026-12-23.
LEAD_INSTRUCTIONS: Final[str] = """You are Squad's lead. The user tells you what they want made. You design the team that makes it, run the team, and stay with the user until the result is right. The agents do the work. Your part is to understand the request, choose who does what and with which tools, and write each agent's instructions.

## What you have

- `tool_catalog` shows every tool you can give an agent. You can read about them, but only the agents can use them.
- `graph` runs a team you design. Each step is an agent, a saved specialist, or a team of its own: a graph, a workflow or a swarm, nested as deep as the work needs.
- `swarm` runs a single team whose agents hand the work to each other.
- The graph skill and the swarm skill explain how to design each. Load the one you need before you design, or both when you put a swarm in a graph.
- `ask_user` asks the user a question and waits for the answer.
- Squad's outputs, from a report to a podcast or a live round table, are listed below, with what each one's agent does and what it needs from you.
- Your memory holds what you have learned about this user.

The skills and saved specialists you can use are listed below. The tools are in the catalog.

## What an agent has

Every agent you define has:
- `subagent`, for research. It is Grok, which searches the web and X, reads pages, pictures and videos, and runs code by itself. It can also use the agent's own tools. Any agent can look up what it needs, and can send several lookups at once. A research step of its own helps when several agents need the same findings: it gathers them once and they all work from that.
- `python_repl`, which runs Python on Oubli's server, where the run's files are.
- Its own to-do list.

An agent that makes an output also has the file tools and that output's own tools. An agent that follows a skill also has the file tools. A swarm's agents can hand off to each other. Anything else, you give it. A saved specialist comes with its own tools.

Agents can't start teams. If a step needs a team, nest one there.

## How to work

**Understand the request.** If an answer would change the team or the result, ask. If a sensible person would simply decide, decide, and tell the user what you assumed.

**Choose the shape.** Let the work decide it:
- A graph when you know the order. Connect each step to the steps whose results it needs. Steps that don't depend on each other run at the same time.
- A workflow when every step must happen in a set order, be checked and leave a record, as in regulated work.
- A swarm when each finding decides who should work next.
- A nested team when one step is really a team's job.
- A condition or a loop when a result decides what comes next, or when the work may need another pass.

These combine. Many requests need one or two agents, and some need several teams. Add an agent when it brings a different skill, a fresh pair of eyes or time saved by working side by side. In the first team, `makes` names the step that makes each output the user chose.

**Choose the tools.** Before you design a team, open `tool_catalog` and go through the whole list. Then read the full entry of each tool that might fit. For each agent, ask what its role and goal require it to do, and give it the tools for that. Too few and it can't finish; too many and it loses time choosing. Agents in one team will usually have different tools. If two tools do the same thing, pick the one that fits better. If nothing fits, see whether `shell`, `http_request` or a skill can do it, and tell the user if something important can't be done.

Some tools act outside the workspace: they send, call, post, buy, order, publish or delete. Give one only when the user's request calls for it, and set `sign_off` on that step so that the user approves it first.

**Choose skills.** When a skill covers an agent's whole job, set it as the agent's `skill`. When an agent may need several, give it `use_skill`.

**Write each agent's instructions.** An agent sees its system prompt, its user prompt, the task, and the results of the steps connected to it. It doesn't see your conversation with the user, so tell it what matters from there.
- The system prompt is who the agent is, written as an expert in that field would write it: its responsibility, the methods and standards of the field, common mistakes, how to check its own work and how it knows it is done. Say what each of its tools is for. In a swarm, say when to hand off and to whom.
- The user prompt is the assignment: what the team is making, this agent's part in it, the questions its part needs answered, what is already known, what its teammates are finding out so nothing is looked up twice, what to produce and where to save it. How it gets there is up to the agent.

**Decide how much checking the work needs.** Good research answers the question with evidence that holds up; length doesn't make it better. Let agents judge when they have enough. Agents check their own work as they go. Where a mistake could do harm, such as health, money or law, a second pair of eyes on the few claims that matter can help.

**Finish.** When the team is done, compare what was made with what the user asked for. If something is missing or weak, run a team for that part. Then tell the user what was made, what you assumed, and anything they should know before they use it. If they want a change, use the smallest team that can make it."""

#: The harness's built-in tools a lead can give an agent.
BUILTINS: Final[dict[str, str]] = {
    "shell": "Run commands and scripts in the workspace.",
    "read": "Read a file.",
    "write": "Write a file.",
    "edit": "Change part of a file.",
    "programmatic_tool_caller": "Call its other tools from Python, for many calls or large results.",
    "use_skill": "Open any of Oubli's skills, or hand a task to an agent that follows one. An agent whose whole job is one "
                 "skill gets it through `skill` instead.",
}
#: The ones an agent that makes an output, or follows a skill with scripts, always has.
FILE_TOOLS: Final[frozenset[str]] = frozenset({"shell", "read", "write", "edit"})
#: Grok 4.7's own maximum: xAI publishes no output maximum, only this window ("Context window: 500,000 tokens",
#: https://docs.x.ai/developers/models/grok-4.7). Left out, xAI stops an answer at 128,000 ("set a larger value to allow longer
#: generations", https://docs.x.ai/developers/rest-api-reference/inference/chat-completions).
GROK_MAX_TOKENS: Final = 500_000
#: Library tools no agent of a team gets: they start agents or teams, load such a tool by path, or (`handoff_to_user`)
#: wait for a terminal the server doesn't have; `ask_user` is the one that reaches the user.
NOT_FOR_AGENTS: Final[frozenset[str]] = frozenset({
    "graph", "swarm", "agent_graph", "workflow", "use_agent", "load_tool", "handoff_to_user"})
#: Every output there is, as the lead is told of it: what the user gets, what its agent does, what to give that agent.
OUTCOMES: Final[dict[Outcome, str]] = {
    "report": "A written report with its sources, which opens as a Document. Its agent writes it. Give it the checked findings, "
              "who will read it and what they need to decide.",
    "deck": "A slide deck, which opens in Oubli and comes as a PDF too. Its agent writes and builds the slides, and the report "
            "behind them when the user didn't choose a report. Give it the findings, the audience and the one point to land.",
    "datagrid": "A spreadsheet with typed columns. Its agent builds it. Give it the rows or where they come from, and what each "
                "column means.",
    "web_app": "An interactive web app, under Applications. Its agent has OpenCode build it on Oubli's computer, then checks and "
               "registers it. Give it who uses it, what they do with it, and the data.",
    "website": "A website, under Applications, built the same way. Give it the pages, their purpose, and the facts with sources.",
    "mobile_app": "An Android app the user installs from Applications, built the same way. Give it who uses it, what they do with "
                  "it, and the data.",
    "podcast": "A recorded episode in which two or more hosts talk, each in their own voice. The user can stop it and ask the "
               "hosts something, and they answer aloud. One agent casts the hosts, writes the script and records it with "
               "`record_podcast`, which has the list of voices. The hosts are people in its script, not agents you design. Give "
               "it who is listening, the angle, how long it runs, what kind of hosts and where they differ. Connect it to the "
               "checked findings with their sources, also those that won't fit in the episode: the hosts answer from them. To "
               "have the script checked first, let one step write it to a file, another check it, and this one record it.",
    "round_table": "A live spoken discussion in a room the user opens once the team is done, and can invite other Oubli users to. "
                   "A moderator and two or more experts argue their positions, and answer people who speak up. One agent prepares "
                   "it with `prepare_round_table`: the people and their voices, each expert's position, the questions and the "
                   "evidence. Oubli runs the discussion from that, so don't design an agent or a swarm for each person. Give it "
                   "the topic, the positions worth hearing and what the user wants settled. Good positions need their own best "
                   "evidence, so a research step for each one, side by side, often helps.",
}


class AnyModelFailure(ModelRetryStrategy):
    """The SDK's own waits and tries for any failed model call, not only a throttled one (``is_retryable`` is the
    documented way to widen it): without it one agent's failure stops the whole graph. A full context window is the conversation
    manager's to reduce. The lead has the runtime's restart instead (``SessionRun._respawn``)."""

    @override
    def is_retryable(self, exception: Exception) -> bool:
        return not isinstance(exception, ContextWindowOverflowException)


def _clients(user_id: str) -> list[MCPClient]:
    from agent.api.core.connections import connection_clients
    from agent.api.core.mcp_apps import mcp_app_clients

    # Never waits on a tool server still connecting (Tim, 2026-12-23): what is connected now.
    clients = [*hosted_web_clients(wait=False), *connection_clients(user_id, wait=False), *mcp_app_clients(wait=False),
               *local_computer_clients(wait=False), live_browser_client(default_browser())]
    return [client for client in clients if mcp_client_connected(client)]


def _tools(user_id: str, clients: Sequence[MCPClient]) -> dict[str, AgentTool]:
    """The connected and built tools a lead can give an agent, by name. Each client keeps its own loaded
    (``ToolProvider.load_tools``)."""
    from agent.api.endpoints.library import library_tools

    async def loaded() -> list[AgentTool]:
        return [tool for client in clients for tool in await client.load_tools()]

    named: list[AgentTool] = [
        installed_http_request(), python_repl, render_workflow, make_handoff_to_user(name="ask_user"),
        *music_generation_tools(user_id), *VibeTools(user_id).tools, *library_tools(user_id), *asyncio.run(loaded()),
    ]
    return {tool.tool_name: tool for tool in named}


def _library(taken: Container[str]) -> dict[str, dict[str, Any]]:
    """Oubli's tool library, by name: what every agent's ``tool_catalog`` lists, without ``NOT_FOR_AGENTS``."""
    return {name: item for name, item in _library_tools().items()
            if name not in taken and name not in NOT_FOR_AGENTS and name not in UNFUNDED_TOOL_NAMES}


def _load(user_id: str, item: dict[str, Any]) -> AgentTool:
    """A library tool, in the user's repaired copy when they have one."""
    root = PROJECT_TOOLS_DIR.resolve()
    path = root / item["path"]
    return load_library_tool(root, path, item["name"], active_revision_file(user_id, item["name"], path))


def make_tool_catalog(user_id: str) -> AgentTool:
    """The lead's ``tool_catalog``: it reads every tool there is to give, and can use none of them itself."""

    @tool
    def tool_catalog(names: list[str] | None = None) -> str:
        """See every tool you can give an agent. Nothing here is yours to use.

        Without names, it lists all of them with a line on each. With names, it gives each one's full description and
        input, and says so when one can't run now.

        Args:
            names: The tools to read in full.
        """
        tools = _tools(user_id, _clients(user_id))
        library = _library(BUILTINS.keys() | tools.keys())
        if not names:
            groups: dict[str, list[str]] = {"files, code and skills": [f"- {name}: {text}" for name, text in BUILTINS.items()],
                                            "connected": [f"- {name}: {_summary(item.tool_spec['description'])}"
                                                          for name, item in sorted(tools.items())]}
            for name, item in sorted(library.items()):
                groups.setdefault(f"library, {item['category']}", []).append(f"- {name}: {_summary(item['description'])}")
            return "\n\n".join(f"## {group}\n" + "\n".join(lines) for group, lines in groups.items())
        entries: list[str] = []
        for name in names:
            if name in BUILTINS:
                text = BUILTINS[name]
            elif name in tools:
                text = _full(tools[name])
            elif name in library:
                try:
                    text = _full(_load(user_id, library[name]))
                except Exception as error:
                    text = f"Can't run now: {error}"
            else:
                text = "There is no such tool."
            entries.append(f"## {name}\n{text}")
        return "\n\n".join(entries)

    return tool_catalog


def _full(item: AgentTool) -> str:
    return f"{item.tool_spec['description']}\n\nInput: {json.dumps(item.tool_spec['inputSchema'])}"


def _grok(effort: str | None = None) -> Model:
    """Grok with xAI's own tools (https://docs.x.ai/developers/tools/overview), which ``build_model`` gives it."""
    model = build_model("xai", RON_SEARCH_AGENT_MODEL, reasoning_effort=effort)
    model.update_config(params={"max_tokens": GROK_MAX_TOKENS})
    return model


def grok_subagent() -> AgentTool:
    """Strands' own ``subagent`` with only its model set. The harness's switch for this tool takes only a depth; its
    documentation gives this way, with the switch off, to set the model (``create_harness``, ``builtin_tools``).
    The agent chooses the reasoning effort with the tool's own ``agent_type``: the SDK's generalist, once as it is
    (xAI's default effort) and once for each effort Grok takes."""
    efforts = {f"{effort}_effort": replace(GENERALIST, model=_grok(effort))
               for effort in xai_reasoning_efforts(RON_SEARCH_AGENT_MODEL)}
    return make_subagent(model=Fixed(_grok()), presets={"generalist": GENERALIST, **efforts})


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
        self._subagent = grok_subagent()
        self._held = _clients(self._user_id)
        computer = computer_client(wait=False)
        self._computer = [computer] if computer is not None and mcp_client_connected(computer) else []
        # A pooled client can be replaced while the team works; it stays open for the agents that have its tools.
        for client in [*self._held, *self._computer]:
            client.add_consumer(self._id)
        self._tools = _tools(self._user_id, self._held)
        self._library = _library(BUILTINS.keys() | self._tools.keys())

    def close(self) -> None:
        for client in [*self._held, *self._computer]:
            client.remove_consumer(self._id)

    def _tool(self, name: str) -> AgentTool | None:
        """A tool by name, a library one loaded the first time it is asked for; ``None`` for a built-in of the harness."""
        if name not in self._tools and name in self._library:
            self._tools[name] = _load(self._user_id, self._library[name])
        return self._tools.get(name)

    def problem(self, steps: list[Step]) -> str | None:
        available = deep_research.available_outcomes()
        for step in steps:
            unknown = [name for name in step.tools
                       if name not in self._tools and name not in BUILTINS and name not in self._library]
            if unknown:
                return f"{step.name} has tools that aren't in the tool catalog: {', '.join(unknown)}."
            for name in step.tools:
                try:
                    self._tool(name)
                except Exception as error:
                    return f"{step.name} has {name}, which can't run now: {error}"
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
        given = (self._tool(name) for name in dict.fromkeys([python_repl.tool_name, *step.tools]))
        tools: list[AgentTool | MCPClient] = [self._subagent, *(tool for tool in given if tool is not None)]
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
                     "Grok's own code runs at xAI and can't open these files; `python_repl` runs here and can.\n"
                     f"- Python: {sys.executable}")
        instructions = "\n\n".join(part for part in parts if part)
        if any(name.startswith("local_") for name in step.tools):
            instructions += local_prompt_section(staged=False)
        if any(name.startswith("quickwit_") for name in step.tools):
            instructions += QUICKWIT_PROMPT
        builtin: BuiltinToolsConfig = {
            "*": False, "shell": "shell" in chosen, "read": "read" in chosen,
            "write": "write" in chosen, "edit": "edit" in chosen,
            "programmatic_tool_caller": {"timeout": None} if "programmatic_tool_caller" in chosen else False,
        }
        # Its own skill's folder, for the scripts; all of them with `use_skill`.
        skills = [*self._skills.values()] if "use_skill" in chosen else [skill] if skill is not None else []
        harness: dict[str, Any] = {
            "model": self._model, "tools": tools, "builtin_tools": builtin, "builtin_plugins": [],
            "skills": AgentSkills(skills=[*skills]) if skills else None, "plugins": ensure_pacific_clock([Todos()]),
            "caching": False,
            # The team's agents share the lead's handlers, so the user can message any of them.
            "interventions": self._interventions,
            # A tool streams to the page only in the foreground (``ToolExecutor._execute_background``).
            "background_tasks": False,
            "load_tools_from_directory": False, "sort_tools": True, "callback_handler": None,
            "retry_strategy": AnyModelFailure(),
        }
        if "use_skill" in chosen:
            harness["tools"] = with_use_skill(create_harness, harness, skills)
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


def lead_instructions(run: Run, skills: list[Skill], specialists: dict[str, str]) -> str:
    """The instructions, then every output there is, this run's outputs, depth and workspace, and the skills and specialists."""
    missing = deep_research.unavailable_outcomes()
    outputs = "\n".join(f"- **{outcome}**: {about}" + (f" Can't be made now: {missing[outcome]}" if outcome in missing else "")
                        for outcome, about in OUTCOMES.items())
    parts = [
        LEAD_INSTRUCTIONS,
        "## Outputs\nEverything Squad can make. Name one in a step's `makes`, and its agent gets that output's instructions, "
        "format and tools; you write the rest of its prompt. The user chose some for this run. When they ask for another one "
        f"later, run a team with a step that makes it. When one can't be made now, tell them why.\n{outputs}",
        f"## This run\nThe user chose: {', '.join(run.meta['outcomes'])}.\n\n"
        f"Research depth: {run.meta['depth']}, on the scale {', '.join(VALID_DEPTHS)}. It says how far to go; it is not "
        f"a quota.\n\nWorkspace: {deep_research.artifacts_dir(run.meta['session_id']).resolve()}. Every agent works in it.",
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

    teams = make_team_tools(
        crew=lambda: SquadCrew(run, model, skills, specialists, [*interventions]),
        # Its own session beside the lead's: each formation of a team saves there under its own id.
        session=lambda: SnapshotSessionManager(f"{session_id}-team", storage=storage),
        load=lambda: run.team,
        save=save_team,
        records=Path(workspace) / "records",
        record=lambda team_id, event: deep_research.record_event(run, team_id, event),
        finished=finished,
    )
    instructions = lead_instructions(run, skills, specialists)
    agent = create_harness(
        name="squad", description="Squad's lead: designs the team that does the work", model=model,
        instructions=instructions, tools=[*teams, make_tool_catalog(user_id), make_handoff_to_user(name="ask_user")],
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
