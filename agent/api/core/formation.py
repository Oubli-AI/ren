"""Squad's ``graph`` and ``swarm`` tools: the team the lead designs, built with Strands' ``GraphBuilder`` and ``Swarm``.

Agents as tools, with tools of our own (https://strandsagents.com/docs/user-guide/sdk/multi-agent/agents-as-tools/,
"Creating custom agent tools"): the lead calls ``graph``, and each step is an agent, a nested formation or a saved
specialist, as deep as the lead chooses; or it calls ``swarm`` when the whole team is one swarm. Only the lead has them:
an agent of a team starts no team of its own. Strands' vended ``graph`` tool runs one acyclic graph of plain agents and takes
"except graph tools" of the caller's; its page sends cycles and conditional edges to this SDK API. All the parts are the
SDK's:

- Graph (https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/): steps, nested formations as nodes ("You can
  use a Graph or Swarm as a node within another Graph"), conditional edges, feedback loops (``reset_on_revisit``, as its
  Feedback Loop example) and the documented "all dependencies complete" condition.
- Swarm (https://strandsagents.com/docs/user-guide/sdk/multi-agent/swarm/): agents that hand the work to each
  other with ``handoff_to_agent``.
- Workflow (https://strandsagents.com/docs/user-guide/sdk/multi-agent/workflow/): a fixed order, as a graph in a
  straight line whose checks can send the work back.
- ``MultiAgentPlugin`` on every level: the planned steps before the work starts, each step's sign-off, and a workflow's
  record of every step.
- ``SnapshotSessionManager`` on every level: a team stopped by a restart runs only what it had not finished.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Mapping
from datetime import datetime, timezone
import math
import re
from pathlib import Path
from typing import Final, Literal, Protocol, override

from pydantic import BaseModel, Field
from strands import Agent, tool
from strands.agent.a2a_agent import A2AAgent
from strands.hooks import AfterNodeCallEvent, BeforeInvocationEvent, BeforeNodeCallEvent
from strands.hooks.events import MultiAgentInitializedEvent
from strands.interrupt import InterruptException
from strands.multiagent import GraphBuilder, Swarm
from strands.multiagent.base import MultiAgentBase, MultiAgentResult, NodeResult, Status
from strands.multiagent.graph import Graph, GraphState
from strands.plugins import MultiAgentPlugin, hook
from strands.session import SnapshotSessionManager
from strands.types.interrupt import InterruptResponseContent
from strands.types.session import encode_bytes_values
from strands.types.tools import AgentTool, ToolContext

JsonDict = dict[str, object]
FormationKind = Literal["workflow", "graph", "swarm"]

GRAPH: Final[str] = "graph"
SWARM: Final[str] = "swarm"
_NAME: Final[re.Pattern[str]] = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


class Member(BaseModel):
    """One agent of a team."""

    name: str = Field(description="Unique in the whole design. Letters, digits, - and _.")
    description: str = Field("", description="What it is responsible for, in one sentence. In a swarm, the others choose "
                                             "who to hand to by it.")
    system_prompt: str = Field("", description="Who the agent is and how it works.")
    user_prompt: str = Field("", description="The agent's assignment.")
    tools: list[str] = Field([], description="The tools its role and goal need, by their names in the tool catalog.")
    skill: str = Field("", description="The skill this agent follows, by name. Its instructions, references and scripts "
                                       "come with it.")
    makes: str = Field("", description="The output this agent makes and saves, by name. It gets that output's file "
                                       "format and tools.")
    sign_off: bool = Field(False, description="The user approves before it starts. A no stops the team there.")


class Step(Member):
    """One step of a formation: an agent, a nested formation, or a saved specialist."""

    formation: str = Field("", description="Instead of an agent: the formation that does this step, by name.")
    specialist: str = Field("", description="Instead of an agent: the saved specialist that does this step, by id. It "
                                            "reads the task and the results of the steps before it.")
    starts_after: Literal["all", "any"] = Field(
        "all", description="Start when all the steps connected to it are done, or any one of them.")


class Connection(BaseModel):
    """The step that needs another's result, or a check that sends work back to an earlier step."""

    from_step: str
    to_step: str
    when_output_contains: str = Field(
        "", description="Follow this connection only when from_step's result contains this text. Required to send work back.")


class Formation(BaseModel):
    """One team. A swarm starts with its first agent and has no connections."""

    name: str = Field(description="Unique in the whole design. Letters, digits, - and _.")
    kind: FormationKind = Field(description="workflow: every step in the order listed, nothing skipped; its only "
                                            "connections send work back. graph: the connections are the order. swarm: "
                                            "the agents hand the work to each other.")
    steps: list[Step] = Field(description="In the order they first run.")
    connections: list[Connection] = Field([], description="A connection to an earlier step sends work back to it.")


class Question(BaseModel):
    """A question of the team's that waits for the user."""

    id: str
    #: Its own name each time it is asked: a step that work comes back to asks again.
    name: str
    reason: object = None


class SavedTeam(BaseModel):
    """A team that has started and not finished: its design, and the questions it waits on."""

    id: str
    #: The tool call running it now; ``id`` is the first one's.
    call: str
    task: str
    start: str
    formations: list[Formation]
    questions: list[Question] = []
    asked: int = 0


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def design_problem(formations: list[Formation], start: str) -> str | None:
    """Why the design can't be built, in words the lead can act on."""
    by_name = {formation.name: formation for formation in formations}
    steps = [step.name for formation in formations for step in formation.steps]
    if len(by_name) != len(formations) or len(set(steps)) != len(steps):
        return "Every formation, and every step in the whole design, needs its own name."
    bad = next((name for name in [*by_name, *steps] if not _NAME.fullmatch(name)), None)
    if bad is not None:
        return f"{bad!r} is not a name: use letters, digits, - and _."
    if start not in by_name:
        return f"start names no formation: {start!r}."
    used = [step.formation for formation in formations for step in formation.steps if step.formation]
    if sorted([start, *used]) != sorted(by_name):
        return "Every formation except start is the step of exactly one other formation."
    for formation in formations:
        order = {step.name: position for position, step in enumerate(formation.steps)}
        if not order:
            return f"{formation.name} has no steps."
        if formation.kind == "swarm":
            if formation.connections or any(step.formation or step.specialist for step in formation.steps):
                return f"{formation.name} is a swarm: its steps are agents and it has no connections."
        for step in formation.steps:
            if not step.formation and not step.specialist and not (step.system_prompt and step.user_prompt):
                return f"{step.name} needs a system_prompt and a user_prompt."
        for link in formation.connections:
            if link.from_step not in order or link.to_step not in order:
                return f"{formation.name} connects {link.from_step} to {link.to_step}, but doesn't have both."
            back = order[link.to_step] <= order[link.from_step]
            if back and not link.when_output_contains:
                return f"{link.from_step} sends work back to {link.to_step}: say when, with when_output_contains."
            if not back and formation.kind == "workflow":
                return f"{formation.name} is a workflow: its steps already run in order, so it only connects back."
    # Each formation is used once and start never, so a formation that start doesn't reach is in a circle.
    reached, frontier = {start}, [start]
    while frontier:
        inner = [step.formation for step in by_name[frontier.pop()].steps if step.formation]
        reached.update(inner)
        frontier.extend(inner)
    return None if len(reached) == len(by_name) else "A formation can't contain itself."


def _output(state: GraphState, step: str) -> str | None:
    """A finished step's result as text."""
    result = state.results.get(step)
    return str(result).casefold() if result is not None and result.status == Status.COMPLETED else None


def _connections(formation: Formation) -> Iterator[tuple[str, str, Callable[[GraphState], bool]]]:
    """The formation's edges, each with its condition.

    A step starts on the documented "all dependencies complete" condition, or on any one when it says so. A step whose
    result sends work back starts nothing after it.
    """
    order = {step.name: position for position, step in enumerate(formation.steps)}
    links = list(formation.connections)
    if formation.kind == "workflow":
        links += [Connection(from_step=before.name, to_step=after.name, when_output_contains="")
                  for before, after in zip(formation.steps, formation.steps[1:])]
    back = [link for link in links if order[link.to_step] <= order[link.from_step]]
    ahead = [link for link in links if link not in back]

    def met(link: Connection, state: GraphState) -> bool:
        text = _output(state, link.from_step)
        return (text is not None and link.when_output_contains.casefold() in text
                and not any(other.from_step == link.from_step and other.when_output_contains.casefold() in text
                            for other in back))

    def sent_back(link: Connection) -> Callable[[GraphState], bool]:
        return lambda state: link.when_output_contains.casefold() in (_output(state, link.from_step) or "")

    def ready(link: Connection, waits: list[Connection]) -> Callable[[GraphState], bool]:
        return lambda state: met(link, state) and all(met(other, state) for other in waits)

    for link in back:
        yield link.from_step, link.to_step, sent_back(link)
    for link in ahead:
        step = formation.steps[order[link.to_step]]
        waits = [other for other in ahead if other.to_step == link.to_step] if step.starts_after == "all" else []
        yield link.from_step, link.to_step, ready(link, waits)


class TeamReport(MultiAgentPlugin):
    """On every level of a team: reports the planned steps before the work starts, asks for each sign-off, and keeps a
    workflow's record: every step's result, check and sign-off with its time."""

    def __init__(self, formation: Formation, path: list[str], events: list[JsonDict], records: Path) -> None:
        super().__init__()
        self.formation, self.path, self.events = formation, path, events
        self._record_file = records / f"{formation.name}.md" if formation.kind == "workflow" else None
        self.steps = {step.name: step for step in formation.steps}
        self.refused: str | None = None

    @property
    @override
    def name(self) -> str:
        return "squad-team"

    def _write(self, entry: str) -> None:
        """Add to the workflow's record. It is only ever added to, so a restart or a repeated step stays in it."""
        if self._record_file is None:
            return
        self._record_file.parent.mkdir(parents=True, exist_ok=True)
        with self._record_file.open("a", encoding="utf-8") as record:
            record.write(f"{entry}\n\n")

    @hook
    def planned(self, event: MultiAgentInitializedEvent) -> None:
        self.events.append({
            "type": "formation_planned", "path": self.path, "name": self.formation.name, "kind": self.formation.kind,
            "steps": [step.model_dump() for step in self.formation.steps],
            "connections": [link.model_dump() for link in self.formation.connections],
        })

    @hook
    def before(self, event: BeforeNodeCallEvent) -> None:
        if not self._signed_off(event):
            return
        self._write(f"## {event.node_id}\nStarted {now()}")

    def _signed_off(self, event: BeforeNodeCallEvent) -> bool:
        if not self.steps[event.node_id].sign_off:
            return True
        about = self.steps[event.node_id].description
        answer = event.interrupt(f"sign-off-{event.node_id}", reason=f'Approve "{event.node_id}"? {about}'.strip())
        approved = str(answer).strip().casefold() in {"y", "yes", "true"}
        self.events.append({"type": "sign_off", "path": self.path, "node_id": event.node_id, "approved": approved,
                            "answer": str(answer), "at": now()})
        self._write(f"## Sign-off for {event.node_id}\n{'Approved' if approved else 'Not approved'} {now()}: {answer}")
        if not approved:
            self.refused = event.node_id
            event.cancel_node = f"The user did not approve {event.node_id}. They answered: {answer}"
        return approved

    @hook
    def after(self, event: AfterNodeCallEvent) -> None:
        if isinstance(event.source, (Graph, Swarm)):
            result = event.source.state.results.get(event.node_id)
            if result is not None and result.status == Status.COMPLETED:
                self._write(f"Finished {now()}\n\n{result}")


def _assign(agent: Agent, step: Step) -> None:
    """The step's user prompt, after what the formation sends it, so its own part is the last thing the agent reads
    (``BeforeInvocationEvent.messages`` is writable)."""

    def brief(event: BeforeInvocationEvent) -> None:
        if not event.messages or not any("text" in block for block in event.messages[-1]["content"]):
            return
        event.messages[-1]["content"] = [*event.messages[-1]["content"], {"text": step.user_prompt}]

    agent.hooks.add_callback(BeforeInvocationEvent, brief)


class Crew(Protocol):
    """What a team's agents are made from, held open while the team works."""

    def problem(self, steps: list[Step]) -> str | None:
        """What is wrong with the steps' tools, skills, specialists and outputs."""
        ...

    def build(self, step: Step) -> Agent | A2AAgent:
        """One step's agent."""
        ...

    def close(self) -> None: ...


class Team:
    """The design as Strands objects: the outer ``Graph`` or ``Swarm`` and the report of every level."""

    def __init__(self, saved: SavedTeam, crew: Crew, session: SnapshotSessionManager, records: Path) -> None:
        self._design = {formation.name: formation for formation in saved.formations}
        self._id, self._crew, self._session, self._records = saved.id, crew, session, records
        self.events: list[JsonDict] = []
        self.reports: list[TeamReport] = []
        self.formation: MultiAgentBase = self._build(saved.start, [])
        # A nested formation is built, and reports, before the one around it.
        self.events.reverse()

    @property
    def refused(self) -> str | None:
        return next((report.refused for report in self.reports if report.refused is not None), None)

    def drain(self) -> list[JsonDict]:
        events = self.events[:]
        self.events.clear()
        return events

    def _agent(self, step: Step) -> Agent | A2AAgent:
        agent = self._crew.build(step)
        if isinstance(agent, Agent):
            _assign(agent, step)
        return agent

    def _build(self, name: str, path: list[str]) -> MultiAgentBase:
        formation = self._design[name]
        report = TeamReport(formation, path, self.events, self._records)
        self.reports.append(report)
        ident = f"{self._id}-{name}"
        if formation.kind == "swarm":
            agents = [agent for step in formation.steps if isinstance(agent := self._agent(step), Agent)]
            return Swarm(agents, id=ident, session_manager=self._session, plugins=[report],
                         execution_timeout=math.inf, node_timeout=math.inf)
        builder = GraphBuilder()
        for step in formation.steps:
            builder.add_node(self._build(step.formation, [*path, step.name]) if step.formation
                             else self._agent(step), step.name)
        order = {step.name: position for position, step in enumerate(formation.steps)}
        waiting: set[str] = set()
        for source, target, condition in _connections(formation):
            builder.add_edge(source, target, condition=condition)
            if order[source] < order[target]:
                waiting.add(target)
        for step in formation.steps:
            if step.name not in waiting:
                builder.set_entry_point(step.name)
        return (builder.set_graph_id(ident).set_session_manager(self._session).set_plugins([report])
                .reset_on_revisit(True).build())


def _tool_use(value: object) -> JsonDict | None:
    """Which tool call a stream belongs to. Its input is in the agent's message, once, not on every event."""
    return {"toolUseId": value.get("toolUseId"), "name": value.get("name")} if isinstance(value, Mapping) else None


def _filter_agent_event(event: Mapping[str, object]) -> JsonDict | None:
    """An agent event's documented fields: text, reasoning, whole messages, tool streams and stops."""
    text = event.get("data")
    if isinstance(text, str):
        return {"data": text}
    reasoning = event.get("reasoningText")
    if isinstance(reasoning, str):
        return {"reasoningText": reasoning}
    message = event.get("message")
    if isinstance(message, Mapping):
        # A model's encrypted reasoning is for that model alone: the page can't read it, and it is most of a long run.
        content = [block for block in message["content"] if "redactedContent" not in block.get("reasoningContent", {})]
        return {"message": encode_bytes_values({**message, "content": content})}
    if event.get("force_stop"):
        return {"force_stop": True, "force_stop_reason": str(event.get("force_stop_reason") or "")}
    tool_stream = event.get("tool_stream_event")
    if not isinstance(tool_stream, Mapping):
        return None
    streamed = tool_stream.get("data")
    inner: JsonDict | str | None = streamed if isinstance(streamed, str) else None
    if isinstance(streamed, Mapping):
        inner = filter_event(streamed)
    if inner is None:
        return None
    return {"tool_stream_event": {"tool_use": _tool_use(tool_stream.get("tool_use")), "data": inner}}


def _node_result(result: object) -> JsonDict | None:
    """How a step ended. What its agents said is already in the run, as their own messages."""
    if not isinstance(result, NodeResult):
        return None
    failed = next(_errors(result), None)
    return {"status": result.status.value, "execution_time": result.execution_time,
            "accumulated_usage": dict(result.accumulated_usage),
            "result": {"type": "exception", "message": failed} if failed is not None else None}


def _errors(result: NodeResult) -> Iterator[str]:
    if isinstance(result.result, Exception):
        yield str(result.result) or type(result.result).__name__
    elif isinstance(result.result, MultiAgentResult):
        for inner in result.result.results.values():
            yield from _errors(inner)


def filter_event(event: Mapping[str, object]) -> JsonDict | None:
    """Keep what the page draws from one ``stream_async`` event, as the docs' ``filter_event`` does (Event
    Serialization, https://strandsagents.com/docs/user-guide/concepts/streaming/)."""
    kind = event.get("type")
    node_id = event.get("node_id")
    if kind == "multiagent_node_stream":
        inner = event.get("event")
        nested = filter_event(inner) if isinstance(inner, Mapping) else None
        return None if nested is None else {"type": kind, "node_id": node_id, "event": nested}
    if kind == "multiagent_node_start":
        return {"type": kind, "node_id": node_id, "node_type": event.get("node_type"), "at": now()}
    if kind == "multiagent_node_stop":
        return {"type": kind, "node_id": node_id, "node_result": _node_result(event.get("node_result")), "at": now()}
    if kind == "multiagent_node_interrupt":
        return {"type": kind, "node_id": node_id, "at": now()}
    if kind == "multiagent_handoff":
        return {"type": kind, "from_node_ids": event.get("from_node_ids"), "to_node_ids": event.get("to_node_ids"),
                "message": event.get("message"), "at": now()}
    if kind == "multiagent_node_cancel":
        return {"type": kind, "node_id": node_id, "message": event.get("message"), "at": now()}
    if kind == "multiagent_result":
        return None
    return _filter_agent_event(event)


def is_step_event(event: Mapping[str, object]) -> bool:
    """True for a formation's own events, however deep: steps starting and ending, handoffs, plans and sign-offs."""
    if event.get("type") == "multiagent_node_stream":
        inner = event.get("event")
        return isinstance(inner, Mapping) and is_step_event(inner)
    return "type" in event


def make_team_tools(
    *,
    crew: Callable[[], Crew],
    session: Callable[[], SnapshotSessionManager],
    load: Callable[[], SavedTeam | None],
    save: Callable[[SavedTeam | None], Awaitable[None]],
    records: Path,
    record: Callable[[str, JsonDict], None],
    finished: Callable[[], str],
) -> list[AgentTool]:
    """The lead's ``graph`` and ``swarm`` tools.

    ``crew`` opens what the team's agents are made from. ``load`` and ``save`` keep the unfinished team. ``record``
    keeps each event of the team under the team's id, ``records`` is the folder of the workflows' records, and
    ``finished`` tells the lead what the run has made. The lead's own stream carries only the steps; what each agent
    says and does is in the record.
    """

    @tool(name=GRAPH, context=True)
    async def graph(
        tool_context: ToolContext, task: str = "", start: str = "", formations: list[Formation] | None = None,
    ) -> AsyncIterator[JsonDict]:
        """Run a team of agents to the end and return what each outer step reported.

        You design the whole team in one call. Each step is an agent you define, a saved specialist, or a formation of
        its own: a nested graph, workflow or swarm, which can hold more, as deep as the work needs. Steps that wait for
        nothing run side by side, and each step reads the results of the steps connected to it.

        Call it without a design only to continue a team that was stopped before it finished.

        Args:
            task: What the whole team is making and what you learned from the user. Every step reads it as background,
                before its own assignment.
            start: The outer formation, by name.
            formations: The outer formation and every nested one, each listed once. A step holds one by its name.
        """
        async for event in _form(tool_context, task, start, formations):
            yield event

    @tool(name=SWARM, context=True)
    async def swarm(tool_context: ToolContext, task: str, name: str, agents: list[Member]) -> AsyncIterator[JsonDict]:
        """Run one swarm to the end and return what each agent reported.

        The agents decide who works next: one works at a time and hands the work to another, until one answers without
        handing off. Use it when the whole team is a single swarm. When a swarm is only part of the work, put it in a
        ``graph`` as a formation of kind swarm.

        Args:
            task: What the whole team is making and what you learned from the user. Every agent reads it as background,
                before its own assignment.
            name: The swarm's name. Letters, digits, - and _.
            agents: The one that starts comes first.
        """
        steps = [Step.model_validate(Member.model_validate(agent).model_dump()) for agent in agents]
        async for event in _form(tool_context, task, name, [Formation(name=name, kind="swarm", steps=steps, connections=[])]):
            yield event

    async def _form(tool_context: ToolContext, task: str, start: str,
                    formations: list[Formation] | None) -> AsyncIterator[JsonDict]:
        members = await asyncio.to_thread(crew)
        try:
            # The crew looks at each tool it is asked for, and a library tool is imported to be looked at.
            saved = await asyncio.to_thread(_team, tool_context.tool_use["toolUseId"], task, start, formations, load(),
                                            members)
            await save(saved)
            async for event in _run(tool_context, saved, members):
                yield event
        finally:
            await asyncio.to_thread(members.close)

    async def _run(tool_context: ToolContext, saved: SavedTeam, members: Crew) -> AsyncIterator[JsonDict]:
        def answers(questions: list[Question]) -> list[InterruptResponseContent]:
            # Raises on a question the user has not answered yet; the lead pauses and this call runs again with the answers.
            return [{"interruptResponse": {"interruptId": question.id,
                                           "response": tool_context.interrupt(question.name, reason=question.reason)}}
                    for question in questions]

        given: str | list[InterruptResponseContent] = answers(saved.questions) if saved.questions else saved.task
        team = await asyncio.to_thread(Team, saved, members, session(), records)

        def keep(events: list[JsonDict]) -> list[JsonDict]:
            for event in events:
                record(saved.id, event)
            return [event for event in events if is_step_event(event)]

        result: MultiAgentResult | None = None
        refusal = ""
        try:
            while True:
                async for event in team.formation.stream_async(given):
                    if isinstance(event.get("result"), MultiAgentResult):
                        result = event["result"]
                    kept = filter_event(event)
                    for step_event in keep([*team.drain(), *([kept] if kept is not None else [])]):
                        yield step_event
                if result is None or result.status != Status.INTERRUPTED:
                    break
                saved.questions = [Question(id=item.id, name=f"{item.id}-{saved.asked + position}", reason=item.reason)
                                   for position, item in enumerate(result.interrupts)]
                saved.asked += len(saved.questions)
                await save(saved)
                given = answers(saved.questions)
        except InterruptException:
            raise
        except Exception as error:
            if team.refused is None:
                await save(None)
                raise
            refusal = f"{error} Nothing after it ran.\n\n"
        for step_event in keep(team.drain()):
            yield step_event
        await save(None)
        if result is not None and result.status != Status.COMPLETED:
            # A swarm at the SDK's 20 agent turns, or a step that failed: Strands ends the team there without raising.
            refusal = "The team stopped before it was finished: a swarm reached 20 agent turns, or a step failed.\n\n"
        steps = "\n\n".join(f"## {name}\n{step}" for name, step in (result.results if result is not None else {}).items())
        yield {"status": "success", "content": [{"text": f"{refusal}{steps}\n\n{finished()}"}]}

    return [graph, swarm]


def _team(call: str, task: str, start: str, formations: list[Formation] | None, saved: SavedTeam | None,
          crew: Crew) -> SavedTeam:
    """The team this call runs: the one it designs, or the one that has not finished."""
    if saved is not None and saved.call == call:
        return saved
    if formations:
        design = [Formation.model_validate(formation) for formation in formations]
        problem = design_problem(design, start) or crew.problem([step for item in design for step in item.steps])
        if problem is not None:
            raise ValueError(problem)
        saved = SavedTeam(id=call, call=call, task=task, start=start, formations=design)
    elif saved is None:
        raise ValueError("There is no unfinished team. Give the team's design.")
    else:
        saved.call = call
    return saved
