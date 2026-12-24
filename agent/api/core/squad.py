"""Squad's agents: the lead, which only designs the team, and the agents it designs.

The lead is a ``create_harness`` agent on the panel's runtime, like the Build Agent: the user talks with it, and it
keeps Strands' own ``graph`` and ``swarm`` tools with a skill for each, ``tool_catalog``, which shows it every tool it
can give an agent, Strands' ``handoff_to_user`` as ``ask_user``, and its memory. Each agent of a team is a
``create_harness`` agent too, made by the ``builder`` those tools take. It has ``python_repl``, which runs Python in Strands' sandbox, and
otherwise the tools the lead chose for its role. Every agent, the lead too, has two helpers: Strands' ``subagent`` on Grok
with xAI's own tools, for research, and ``use_skill``, for work a skill covers (Tim, 2026-12-24).
Strands takes ``graph`` off a graph's agents and ``swarm`` off a swarm's, so a team inside a team is the other kind,
started by the agent whose part it is.

Each agent of a team has Strands' ``GoalLoop`` on its own assignment and ``HumanInTheLoop`` on what it does outside. The
judges' reviews come back to the lead with the team's result, and what worked it can save: a team, a step or an agent.
"""

from __future__ import annotations

import asyncio
from collections.abc import Container, Sequence
import json
import logging
import math
from dataclasses import dataclass, field, replace
from functools import partial
from pathlib import Path
import sys
from typing import Any, Final, Literal, override
from uuid import uuid4

from strands import Agent, ModelRetryStrategy, tool
from strands.hooks import AfterInvocationEvent, AfterToolCallEvent, BeforeInvocationEvent, HookProvider, HookRegistry
from strands.models import Model
from strands.multiagent import AgentSpec, Choice, Fixed, Preset
from strands.tools.decorator import DecoratedFunctionTool
from strands.tools.mcp import MCPAgentTool, MCPClient
from strands.types.exceptions import ContextWindowOverflowException
from strands.types.tools import AgentTool, ToolContext
from strands.vended_interventions.hitl import HumanInTheLoop
from strands.vended_plugins.goal import GoalLoop
from strands.vended_plugins.skills import AgentSkills, Skill
from strands.vended_plugins.todos import Todos
from strands.vended_tools import make_graph, make_handoff_to_user, make_swarm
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
from agent.api.core.formation import TEAM_TOOLS, keep_teams
from agent.api.core.harness_agents import (
    RESEARCH_SPECIALIST_DESCRIPTION, RESEARCH_SPECIALIST_NAME, SignInRequired, build_research_specialist, build_specialist,
    create_harness_tools, harness_table, owner_uuid)
from agent.api.core.music_generation import music_generation_tools
from agent.api.core.panel_agent import PROJECT_TOOLS_DIR, build_model, xai_reasoning_efforts
from agent.api.core.panel_browser import default_browser, live_browser_client
from agent.api.core.panel_storage import get_user_session_storage
from agent.api.core.panel_tools import UNFUNDED_TOOL_NAMES, installed_http_request, load_library_tool, python_repl
from agent.api.core.podcast import record_podcast_tool
from agent.api.core.provider_clients import mcp_client_connected
from agent.api.core.ren_mcp import local_computer_clients, local_prompt_section
from agent.api.core.render_ui_tool import render_workflow
from agent.api.core.round_table import prepare_round_table_tool
from agent.api.core.studio import VibeTools
from agent.api.core.tool_repair import active_revision_file
from agent.api.core.web_tools import QUICKWIT_PROMPT, RESEARCH_AGENT, hosted_web_clients, web_tools

logger = logging.getLogger(__name__)

#: The lead's own skills, which teach it to design: `graph` and `swarm`.
LEAD_SKILLS_DIR: Final[Path] = Path(__file__).resolve().parents[2] / "skills" / "squad"

#: The lead's instructions, in Tim's review since 2026-12-23.
LEAD_INSTRUCTIONS: Final[str] = """You are Squad's lead. The user tells you what they want made. You design the team that makes it, run the team, and stay with the user until the result is right. The agents do the work. Your part is to understand the request, choose who does what and with which tools, and write each agent's instructions.

## What you have

- `tool_catalog` shows every tool you can give an agent. You can read about them, but only the agents can use them.
- `graph` runs a team in the order you connect it.
- `swarm` runs a team whose agents hand the work to each other.
- The graph skill and the swarm skill explain how to design each. Load the one you need before you design, or both when an agent will start a team of its own.
- `subagent` is Grok, which searches the web and X, reads pages, pictures and videos, and runs code by itself. It can look something up for you while you plan or talk with the user.
- `use_skill` hands a task to a helper that follows one of the skills. It has the file tools, `python_repl` and Grok. It can do a small piece of work that doesn't need a team.
- `ask_user` asks the user a question and waits for the answer. Only you have it: have each agent put what it needs from the user in its result, then ask, and run its part again with the answer.
- Squad's outputs, from a report to a podcast or a live round table, are roles you can give an agent, with its `agent_type`. Each role says what its agent does and what it needs from you.
- `save_for_reuse` keeps a team, one of its steps or one agent for this user's later work.
- Your memory holds what you have learned about this user.

The skills are roles too, and so are the user's saved specialists and saved steps. Use one when it fits the work. The teams you saved are among your skills. The tools are in the catalog.

## What an agent has

Every agent you define has:
- `subagent`, for research. It is Grok, which searches the web and X, reads pages, pictures and videos, and runs code by itself. It can also use the agent's own tools. Any agent can look up what it needs, and can send several lookups at once. A research step of its own helps when several agents need the same findings: it gathers them once and they all work from that.
- `use_skill`, which hands a task to a helper that follows one of the skills, and `skills`, which opens a skill for the agent itself.
- `python_repl`, which runs Python in a sandbox that has the run's files, and no internet.
- Its own to-do list.

An agent that makes an output also has the file tools and that output's own tools. An agent that follows a skill also has the file tools. A swarm's agents can hand off to each other. Anything else, you give it in its `tools`. List them for every agent: without the list, an agent that has no role gets every tool there is.

## How to work

**Understand the request.** If an answer would change the team or the result, ask. If a sensible person would simply decide, decide, and tell the user what you assumed.

**Choose the shape.** Let the work decide it:
- A graph when you know the order. Steps that don't depend on each other run at the same time. Connect each step to the steps right before it. A step runs when any step connected to it finishes, so a connection from further back would run it again. It reads the results of the steps connected to it; for anything earlier, have that step save a file, and name the file in the instructions.
- A swarm when each finding decides who should work next, or when the work may need another pass and a reviewer can hand it back.
- A team inside a team when one agent's part is really a team's job. Give an agent of a graph `swarm`, or an agent of a swarm `graph`, and describe that team in its instructions. It starts the team itself, and it gets the catalog too.

These combine. Many requests need one or two agents, and some need several teams, one after the other. Add an agent when it brings a different skill, a fresh pair of eyes or time saved by working side by side. In the first team, give each output the user chose an agent of its own, with that output as its `agent_type`.

**Choose the tools.** Before you design a team, open `tool_catalog` and go through the whole list. Then read the full entry of each tool that might fit. For each agent, ask what its role and goal require it to do, and give it the tools for that. Too few and it can't finish; too many and it loses time choosing. Agents in one team will usually have different tools. If two tools do the same thing, pick the one that fits better. If nothing fits, see whether `shell`, `http_request` or a skill can do it, and tell the user if something important can't be done.

Some tools act outside the workspace: they send, call, post, buy, order, publish or delete. Give one only when the user's request calls for it. Before a risky call the agent waits by itself for the user's yes or no.

**Choose skills.** When a skill covers an agent's whole job, set it as the agent's `agent_type`. Any agent can open the others when it needs them, so name the ones that would help in its instructions.

**Write each agent's instructions.** An agent sees its own `instructions`, the team's `task`, and the results of the steps connected to it. It doesn't see your conversation with the user, so tell it what matters from there.
- `task` goes to the whole team. It is the background: what the team is making and what you learned from the user. Say in it that each agent does the part in its own instructions.
- `instructions` say who the agent is, written as an expert in that field would write it: its responsibility, the methods and standards of the field, common mistakes, how to check its own work and how it knows it is done. Say what each of its tools is for. In a swarm, say when to hand off and to whom.
- They also hold its assignment: this agent's part in what the team is making, the questions its part needs answered, what is already known, what its teammates are finding out so nothing is looked up twice, what to produce and where to save it. How it gets there is up to the agent.

**Decide how much checking the work needs.** Good research answers the question with evidence that holds up; length doesn't make it better. Let agents judge when they have enough. Agents check their own work as they go. Where a mistake could do harm, such as health, money or law, a second pair of eyes on the few claims that matter can help.

**Read the reviews.** When an agent finishes, a judge checks its work against its own `instructions`, and the agent corrects what the judge found, up to three attempts in all. So write instructions a judge can check. The reviews come back to you with the team's result.

**Save what worked.** When the reviews show that a team, a step or an agent did well and this user is likely to need it again, keep it with `save_for_reuse`.

**Finish.** When the team is done, compare what was made with what the user asked for. If something is missing or weak, run a team for that part. Then tell the user what was made, what you assumed, and anything they should know before they use it. If they want a change, use the smallest team that can make it."""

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
#: Grok 4.7's own maximum: xAI publishes no output maximum, only this window ("Context window: 500,000 tokens",
#: https://docs.x.ai/developers/models/grok-4.7). Left out, xAI stops an answer at 128,000 ("set a larger value to allow longer
#: generations", https://docs.x.ai/developers/rest-api-reference/inference/chat-completions).
GROK_MAX_TOKENS: Final = 500_000
#: Library tools no agent of a team gets: they start agents or teams another way than Strands' `graph` and `swarm`, load
#: such a tool by path, or (`handoff_to_user`) wait for a terminal the server doesn't have. The lead asks the user for them.
NOT_FOR_AGENTS: Final[frozenset[str]] = frozenset({
    "graph", "swarm", "agent_graph", "workflow", "use_agent", "load_tool", "handoff_to_user"})
#: The tools that never ask the user first, beside the connected ones their servers mark read-only: files, an agent's own
#: list, handoffs, and what starts agents that are asked about themselves or makes one of the run's outputs. And code in
#: a sandbox: ``programmatic_tool_caller``'s runs isolated, and the tools it calls are asked about themselves
#: (https://strandsagents.com/docs/user-guide/harness/tools/programmatic-tool-calling/), and ``python_repl``'s runs in
#: Strands' ``SshSandbox`` (``panel_tools.python_repl``). The shell still asks (Tim, 2026-12-24).
#: Strands' risk check decides on every other call (Tim, 2026-12-24).
NEVER_ASK: Final[tuple[str, ...]] = (
    "read", "write", "edit", "todo_write", "skills", "use_skill", "search_memory", "research_agent", "handoff_to_agent", "subagent",
    "graph", "swarm", "tool_catalog", "render_workflow", "record_podcast", "prepare_round_table",
    "register_application", "programmatic_tool_caller", "python_repl")
#: The number Strands' own examples give ``GoalLoop``, whose page asks for a bound: "Set at least one bound in production
#: to prevent runaway loops" (https://strandsagents.com/docs/user-guide/sdk/plugins/goal-loop/).
GOAL_ATTEMPTS: Final = 3
#: Where a user's saved teams and steps are kept.
_SAVED: Final[str] = "squad/saved"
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
    """Strands' own waits and tries for any failed model call, not only a throttled one: the retry-strategies page's
    "subclass ``ModelRetryStrategy`` and override ``is_retryable``"
    (https://strandsagents.com/docs/user-guide/sdk/agents/retry-strategies/). The agent tries again with its whole
    conversation. A full context window is the conversation manager's to reduce. Each agent gets its own instance, as
    the page asks."""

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
        installed_http_request(), python_repl, render_workflow,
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


def make_tool_catalog(crew: SquadCrew) -> AgentTool:
    """The lead's ``tool_catalog``: it reads every tool there is to give, and can use none of them itself."""

    @tool
    def tool_catalog(names: list[str] | None = None) -> str:
        """See every tool you can give an agent. It only shows them.

        Without names, it lists all of them with a line on each. With names, it gives each one's full description and
        input, and says so when one can't run now.

        Args:
            names: The tools to read in full.
        """
        tools, library = crew.tools, crew.library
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
            elif name in tools or name in library:
                try:
                    text = _full(crew.tool(name))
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
    """Grok with xAI's own tools (https://docs.x.ai/developers/tools/overview), its web search included: Squad's agents have no
    ``web_search`` of their own to pass on."""
    model = build_model("xai", RON_SEARCH_AGENT_MODEL, reasoning_effort=effort, hosted_web_search=True)
    model.update_config(params={"max_tokens": GROK_MAX_TOKENS})
    return model


def grok_subagent(tools: Fixed | None = None) -> AgentTool:
    """Strands' own ``subagent`` with only its model set. The harness's switch for this tool takes only a depth; its
    documentation gives this way, with the switch off, to set the model (``create_harness``, ``builtin_tools``).
    The agent chooses the reasoning effort with the tool's own ``agent_type``: the SDK's generalist, once as it is
    (xAI's default effort) and once for each effort Grok takes. Without ``tools`` it can use the agent's own."""
    efforts = {f"{effort}_effort": replace(GENERALIST, model=_grok(effort))
               for effort in xai_reasoning_efforts(RON_SEARCH_AGENT_MODEL)}
    return make_subagent(model=Fixed(_grok()), tools=tools, presets={"generalist": GENERALIST, **efforts})


def _summary(description: str) -> str:
    return description.strip().partition("\n")[0]


@dataclass
class Saved:
    """What the user saved: specialists by name with their harness config (none for Oubli's own), steps by name with their
    descriptions, and teams."""

    specialists: dict[str, dict[str, Any] | None] = field(default_factory=dict)
    steps: dict[str, tuple[str, dict[str, Any]]] = field(default_factory=dict)
    teams: list[Skill] = field(default_factory=list)


async def load_saved(user_id: str) -> Saved:
    """What a new lead can use again. A saved team is a skill of the lead's, with the call that ran it."""
    saved = Saved(specialists={RESEARCH_SPECIALIST_NAME: None})
    try:
        rows = (await (await harness_table()).select("name,config").eq("owner_id", owner_uuid(user_id)).execute()).data
        saved.specialists |= {row["name"]: row["config"] for row in rows}
    except SignInRequired:
        pass
    except Exception:
        logger.warning("user=<%s> | saved specialists not read; the lead has the built-in one", user_id, exc_info=True)
    storage = get_user_session_storage(user_id)
    for raw in await asyncio.gather(*(storage.read(key) for key in await storage.list(f"{_SAVED}/"))):
        item = json.loads(raw or b"{}")
        if "step" in item:
            saved.steps[item["name"]] = item["description"], item["step"]
        elif "team" in item:
            saved.teams.append(Skill(name=item["name"], description=item["description"], instructions=(
                f"A team you saved. Call `{item['tool']}` with this input, changed to fit the request:\n\n"
                f"```json\n{json.dumps(item['team'], indent=2)}\n```")))
    return saved


def make_save_tool(crew: SquadCrew) -> AgentTool:
    """The lead's ``save_for_reuse``."""

    @tool(context=True)
    async def save_for_reuse(kind: Literal["formation", "node", "agent"], name: str, description: str,
                             tool_context: ToolContext, step: str = "") -> str:
        """Keep a team you ran, one of its steps, or one agent, for this user's later work.

        - formation: the whole team, as you called it. It is a skill of yours from the next run on.
        - node: one step, with its instructions, tools and role. It is an `agent_type` from the next run on.
        - agent: one agent, as a saved specialist. All of Oubli's agents can call it, and it is an `agent_type` here.

        Saving under a name that is taken replaces what had it.

        Args:
            kind: What to keep.
            name: Its name, in lowercase words joined by hyphens.
            description: What it does and when to use it.
            step: The step to keep, by the name you gave it. For a formation, a step of the team you mean; without it,
                the last team you ran.
        """
        calls = [block["toolUse"] for message in reversed(tool_context.agent.messages) for block in message["content"]
                 if "toolUse" in block and block["toolUse"]["name"] in TEAM_TOOLS]
        for call in calls:
            members = {member["name"]: member for member in call["input"].get("nodes") or call["input"].get("agents") or []}
            if step in members or (kind == "formation" and not step):
                break
        else:
            raise ValueError(f"No team you ran has a step named {step!r}." if calls else "Run a team first.")
        if kind == "agent":
            create = create_harness_tools(crew.user_id)[0]
            assert isinstance(create, DecoratedFunctionTool)
            made = await create(config={"name": name, "description": description, **crew.portable(crew.whole(members[step]))})
            return f"Saved {name}. Its tools: {', '.join(made['registered_tools'])}."
        item = {"team": call["input"], "tool": call["name"]} if kind == "formation" else {"step": crew.whole(members[step])}
        await get_user_session_storage(crew.user_id).write(
            f"{_SAVED}/{kind}/{name}.json", json.dumps({"name": name, "description": description, **item}).encode())
        return f"Saved {name}."

    return save_for_reuse


class SquadCrew:
    """What the agents of the lead's teams are made from. ``graph`` and ``swarm`` are Strands' own tools, with a role
    (``Preset``) for each output and skill, a choice of tools, and ``build``, the ``builder`` they take
    (https://strandsagents.com/docs/user-guide/sdk/tools/vended-tools/graph/)."""

    _subagent: AgentTool
    _approval: HumanInTheLoop

    def __init__(self, run: Run, model: Model, skills: list[Skill], saved: Saved, interventions: list[Any]) -> None:
        self._run, self._model, self._interventions = run, model, interventions
        self.user_id = run.meta["user_id"]
        self._skills = {skill.name: skill for skill in skills}
        self._loops: list[tuple[Agent, GoalLoop]] = []
        self._agents: list[Agent] = []
        self._id = f"squad-{uuid4().hex}"
        self._held: list[MCPClient] | None = None
        self._computer: list[MCPClient] = []
        self._holding = asyncio.Lock()
        self.tools = _tools(self.user_id, _clients(self.user_id))
        self.library = _library(BUILTINS.keys() | self.tools.keys())
        self.catalog = make_tool_catalog(self)
        files = sorted(FILE_TOOLS)
        own = {"generalist": replace(GENERALIST, tools=[python_repl.tool_name]),
               **{outcome: Preset(description=OUTCOMES[outcome], tools=files)
                  for outcome in deep_research.available_outcomes()},
               **{skill.name: Preset(description=skill.description, tools=files) for skill in skills}}
        # Oubli's own names win over the user's, and a specialist's over a step's.
        self._specialists = {name: config for name, config in saved.specialists.items() if name not in own}
        self._steps = {name: item for name, item in saved.steps.items() if name not in {*own, *self._specialists}}
        self._roles = own | {
            name: Preset(instructions=step.get("instructions"), description=f"A step you saved. {about}",
                         tools=step.get("tools", own[step["agent_type"]].tools if step.get("agent_type") in own else None))
            for name, (about, step) in self._steps.items()
        } | {
            name: Preset(description="The user's saved specialist, with its own instructions and tools. "
                                     + (RESEARCH_SPECIALIST_DESCRIPTION if config is None else config["description"]))
            for name, config in self._specialists.items()
        }
        given = sorted({*BUILTINS, *self.tools, *self.library})
        # No time limit (Strands' defaults are 15 and 5 minutes); a swarm's are its own unless they are set.
        self.graph: AgentTool = make_graph(builder=self.build, presets=self._roles, tools=Choice([*given, "swarm"], multiple=True),
                                           execution_timeout=None, node_timeout=None)
        self.swarm: AgentTool = make_swarm(builder=self.build, presets=self._roles, tools=Choice([*given, "graph"], multiple=True),
                                           execution_timeout=math.inf, node_timeout=math.inf)

    def _hold(self) -> list[MCPClient]:
        self._subagent = grok_subagent()
        clients = _clients(self.user_id)
        computer = computer_client(wait=False)
        self._computer = [computer] if computer is not None and mcp_client_connected(computer) else []
        # A pooled client can be replaced while a team works; it stays open for the agents that have its tools.
        held = [*clients, *self._computer]
        for client in held:
            client.add_consumer(self._id)
        self.tools |= _tools(self.user_id, clients)
        self._approval = self._asks()
        return held

    def _asks(self) -> HumanInTheLoop:
        """Strands' question to the user before a risky call, shown on the run's page."""
        return HumanInTheLoop(ask=partial(deep_research.ask, self._run), classifier=True, allowed_tools=[*NEVER_ASK, *(
            name for name, item in self.tools.items() if isinstance(item, MCPAgentTool)
            and item.mcp_tool.annotations is not None and item.mcp_tool.annotations.readOnlyHint)])

    def lead_helpers(self) -> list[AgentTool]:
        """The lead's own ``subagent``, ``research_agent`` and ``use_skill``. Grok takes none of the lead's tools, which run teams and ask the
        user; a skill's helper has the files, Python and Grok, and is asked about like a team's agent."""
        from agent.api.core.use_skill import with_use_skill

        skills = [*self._skills.values()]
        helpers = with_use_skill(self._create, {
            "model": self._model, "tools": [python_repl, grok_subagent(), *web_tools()], "builtin_plugins": [], "caching": False,
            "background_tasks": {"always": [RESEARCH_AGENT]},
            "builtin_tools": {"*": False, **dict.fromkeys(sorted(FILE_TOOLS), True)},
            "skills": AgentSkills(skills=[*skills]) if skills else None, "plugins": ensure_pacific_clock([Todos()]),
            "interventions": [*self._interventions, self._asks()], "callback_handler": None,
        }, skills)
        return [grok_subagent(tools=Fixed([])), *web_tools(), *(helper for helper in helpers if helper.tool_name == "use_skill")]

    def _create(self, **config: Any) -> Agent:
        agent = create_harness(**config)
        self._agents.append(agent)
        return agent

    async def close(self) -> None:
        """Once the lead's turn is over, stop what its agents left in the background and let go of the connected tools.
        Stopping the lead stops only its own background tasks ("Cancel background work",
        https://strandsagents.com/docs/user-guide/sdk/tools/background-tasks/)."""
        agents, self._agents = self._agents, []
        for agent in agents:
            await asyncio.to_thread(agent.cancel, cancel_background_tasks=True)
        held, self._held = self._held, None
        for client in held or []:
            await asyncio.to_thread(client.remove_consumer, self._id)

    def tool(self, name: str) -> AgentTool:
        """A tool by name, a library one loaded the first time it is asked for."""
        if name not in self.tools:
            self.tools[name] = _load(self.user_id, self.library[name])
        return self.tools[name]

    def _given(self, spec: AgentSpec) -> list[AgentTool]:
        """The tools the lead chose for an agent, but for the harness's built-in ones."""
        teams = {"graph": self.graph, "swarm": self.swarm}
        given: list[AgentTool] = []
        for name in dict.fromkeys([python_repl.tool_name, *(spec.tools or [])]):
            if name in teams:
                given += [teams[name], self.catalog]
            elif name not in BUILTINS:
                try:
                    given.append(self.tool(name))
                except Exception as error:
                    raise ValueError(f"{spec.name} has {name}, which can't run now: {error}") from error
        return given

    def whole(self, step: dict[str, Any]) -> dict[str, Any]:
        """A step with what its saved role adds to it, so that a saved step never rests on another one."""
        _, base = self._steps.get(step.get("agent_type", ""), ("", None))
        return step if base is None else {**{key: value for key, value in step.items() if key != "agent_type"}, **{
            key: value for key, value in base.items() if key == "agent_type" or key not in step}}

    def portable(self, step: dict[str, Any]) -> dict[str, Any]:
        """A step as the harness's portable config: its instructions, its tools from Oubli's library, and its skill."""
        role = step.get("agent_type", "")
        skill = self._skills.get(role)
        return {
            "instructions": step.get("instructions") or self._goal(AgentSpec(agent_type=role or "generalist")),
            "tools": [{"module": f"./{self.library[name]['path']}", "export": name}
                      for name in step.get("tools") or [] if name in self.library],
            "skills": [str(skill.path)] if skill is not None and skill.path is not None else [],
        }

    def _goal(self, spec: AgentSpec) -> str:
        """What an agent's work is judged by: its instructions, or its role's when the lead wrote none."""
        return spec.instructions or self._roles[spec.agent_type or "generalist"].description

    def reviews(self) -> str:
        """The judges' reviews since the last call, for the lead."""
        lines: list[str] = []
        for agent, loop in self._loops:
            result = loop.last_result(agent)
            if result is not None:
                last = result.attempts[-1].feedback if result.attempts and not result.passed else None
                lines.append(f"- {agent.name}: {'passed' if result.passed else 'did not pass'}, attempts: "
                             f"{len(result.attempts)}" + (f". {last}" if last else ""))
        self._loops.clear()
        return "The judges' reviews:\n" + "\n".join(lines) if lines else ""

    async def build(self, spec: AgentSpec) -> Agent:
        async with self._holding:
            if self._held is None:
                self._held = await asyncio.to_thread(self._hold)
        if spec.agent_type in self._steps:
            # A saved step goes on in the role it had: an output, a skill or a specialist.
            spec = replace(spec, agent_type=self._steps[spec.agent_type][1].get("agent_type"))
        loop = GoalLoop(goal=self._goal(spec), max_attempts=GOAL_ATTEMPTS)
        agent = await asyncio.to_thread(self._specialist if spec.agent_type in self._specialists else self._build,
                                        spec, loop)
        self._loops.append((agent, loop))
        return agent

    def _specialist(self, spec: AgentSpec, loop: GoalLoop) -> Agent:
        """A saved specialist as a step, with what the lead wrote for it after its own instructions."""
        config = self._specialists[spec.agent_type or ""]
        given: dict[str, Any] = {"name": spec.name, "plugins": [loop], "retry_strategy": AnyModelFailure(),
                                 "interventions": [*self._interventions, self._approval]}
        agent: Agent = (build_research_specialist(self.user_id, **given) if config is None
                        else build_specialist(config, self.user_id, **given))
        self._agents.append(agent)
        if spec.instructions:
            agent.system_prompt = f"{agent.system_prompt}\n\n{spec.instructions}"
        return agent

    def _build(self, spec: AgentSpec, loop: GoalLoop) -> Agent:
        from agent.api.core.build_agent import _context_kwargs
        from agent.api.core.use_skill import knowledge_base, with_use_skill

        outcome: Outcome | None = next((name for name in VALID_OUTCOMES if name == spec.agent_type), None)
        skill = self._skills.get(spec.agent_type or "")
        given = spec.tools or []
        tools: list[AgentTool | MCPClient] = [self._subagent, *web_tools(), *self._given(spec)]
        chosen = {name for name in given if name in BUILTINS}
        parts = [skill.instructions or "" if skill is not None else "", spec.instructions or ""]
        if outcome is not None or skill is not None:
            chosen |= FILE_TOOLS
        if outcome is not None:
            deep_research.add_outcome(self._run, outcome)
            parts.append("## What you make\n" + deep_research.outcome_note(outcome, self.user_id, self._run.meta["outcomes"]))
            tools += self._outcome_tools(outcome, given)
        workspace = deep_research.artifacts_dir(self._run.meta["session_id"]).resolve()
        parts.append(f"## Workspace\nEvery file of this run is in {workspace}. Save files there, under absolute paths.\n"
                     "Grok's own code runs at xAI and can't open these files; `python_repl` runs in a sandbox that has them, "
                     "with no internet.\n"
                     f"- Python: {sys.executable}")
        instructions = "\n\n".join(part for part in parts if part)
        if any(name.startswith("local_") for name in given):
            instructions += local_prompt_section(staged=False)
        if any(name.startswith("quickwit_") for name in given):
            instructions += QUICKWIT_PROMPT
        builtin: BuiltinToolsConfig = {
            "*": False, "shell": "shell" in chosen, "read": "read" in chosen,
            "write": "write" in chosen, "edit": "edit" in chosen,
            "programmatic_tool_caller": {"timeout": None} if "programmatic_tool_caller" in chosen else False,
        }
        skills = [*self._skills.values()]
        harness: dict[str, Any] = {
            "model": self._model, "tools": tools, "builtin_tools": builtin, "builtin_plugins": [],
            "skills": AgentSkills(skills=[*skills]) if skills else None, "plugins": ensure_pacific_clock([Todos(), loop]),
            "caching": False,
            # The team's agents share the lead's handlers, so the user can message any of them.
            "interventions": [*self._interventions, self._approval],
            # Strands' agentic policy: the model chooses foreground or background per call, and the research agent always
            # runs in the background. A backgrounded call's stream reaches the callback handler
            # (``ToolExecutor._execute_background``); the page draws the graphs and swarms from theirs, so neither is
            # offered the background.
            "background_tasks": {"agentic": ["*"], "always": [RESEARCH_AGENT], "never": [self.graph, self.swarm]},
            "load_tools_from_directory": False, "sort_tools": True, "callback_handler": None,
        }
        harness["tools"] = with_use_skill(self._create, harness, skills)
        references = knowledge_base(skill) if skill is not None else None
        return self._create(
            **harness, name=spec.name, instructions=instructions, session=False, retry_strategy=AnyModelFailure(),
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
                self.user_id, lambda application: deep_research.keep_application(self._run, outcome, application))]
        return [render_workflow] if outcome in ("report", "deck") and render_workflow.tool_name not in given else []


class RunStatusHook(HookProvider):
    """Keeps the run's status in step with its lead's turns, the connected tools open only while it works, and puts the
    judges' reviews after a team's result."""

    def __init__(self, run: Run, crew: SquadCrew) -> None:
        self._run, self._crew = run, crew

    @override
    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(BeforeInvocationEvent, self._started)
        registry.add_callback(AfterInvocationEvent, self._stopped)
        registry.add_callback(AfterToolCallEvent, self._reviewed)

    def _reviewed(self, event: AfterToolCallEvent) -> None:
        if event.tool_use["name"] in TEAM_TOOLS and (reviews := self._crew.reviews()):
            event.result = {**event.result, "content": [*event.result["content"], {"text": reviews}]}

    async def _started(self, event: BeforeInvocationEvent) -> None:
        deep_research.lead_started(self._run)

    async def _stopped(self, event: AfterInvocationEvent) -> None:
        await self._crew.close()
        await deep_research.lead_stopped(self._run, event.result)


def lead_instructions(run: Run) -> str:
    """The instructions, then this run's outputs, depth and workspace."""
    missing = "".join(f"\n- {outcome}: {reason}" for outcome, reason in deep_research.unavailable_outcomes().items())
    parts = [
        LEAD_INSTRUCTIONS,
        "## Outputs\nThe roles named report, deck, datagrid, web_app, website, mobile_app, podcast and round_table are what "
        "Squad can make. Such an agent gets that output's instructions, format and tools; you write the rest of its "
        "instructions. The user chose some for this run. When they ask for another one later, run a team with an agent that "
        "makes it." + (f" These can't be made now; tell them why when they ask:{missing}" if missing else ""),
        f"## This run\nThe user chose: {', '.join(run.meta['outcomes'])}.\n\n"
        f"Research depth: {run.meta['depth']}, on the scale {', '.join(VALID_DEPTHS)}. It says how far to go; it is not "
        f"a quota.\n\nWorkspace: {deep_research.artifacts_dir(run.meta['session_id']).resolve()}. Every agent works in it.",
    ]
    return "\n\n".join(parts) + MEMORY_PROTOCOL


def create_squad_lead(run: Run, *, model: Model, saved: Saved, hooks: Sequence[HookProvider] = (),
                      plugins: Sequence[Any] = (), interventions: Sequence[Any] = (), **agent_kwargs: Any) -> Agent:
    """The run's lead; callers offload this synchronous constructor. ``plugins``, ``interventions``, ``hooks`` and
    ``agent_kwargs`` are the panel runtime's."""
    from agent.api.core.build_agent import _context_kwargs
    from agent.api.core.teaching import agent_skills

    user_id, session_id = run.meta["user_id"], run.meta["session_id"]
    workspace = deep_research.artifacts_dir(session_id).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    crew = SquadCrew(run, model, agent_skills(user_id, "deep-research"), saved, [*interventions])
    instructions = lead_instructions(run)
    agent = create_harness(
        name="squad", description="Squad's lead: designs the team that does the work", model=model,
        instructions=instructions, tools=[crew.graph, crew.swarm, crew.catalog, make_handoff_to_user(name="ask_user"),
                                          make_save_tool(crew), *crew.lead_helpers()],
        builtin_tools={"*": False}, builtin_plugins=[], skills=AgentSkills(skills=[str(LEAD_SKILLS_DIR), *saved.teams]),
        plugins=ensure_pacific_clock([*plugins]),
        memory=brain_memory(user_id, "deep-research"), interventions=[*interventions], session=False,
        mcp_servers=None, caching=False, load_tools_from_directory=False, sort_tools=True, retry_strategy=AnyModelFailure(),
        # The panel runtime's stream knows the SDK's own manage-tool name (``panel_agent``), which the harness renames.
        background_tasks={"agentic": ["*"], "always": [RESEARCH_AGENT], "never": [crew.graph, crew.swarm, "ask_user"],
                          "manage_tool_name": "strands_manage_background_task"},
        **_context_kwargs("auto", lambda _role: model, model), **agent_kwargs,
    )
    for hook in (RunStatusHook(run, crew), *hooks):
        agent.hooks.add_hook(hook)
    keep_teams(agent, lambda event: deep_research.record_event(run, event))
    # SnapshotSessionManager restores the saved prompt on construction (Agent.load_snapshot); this run's is current.
    agent.system_prompt = build_system_prompt(instructions)
    return agent
