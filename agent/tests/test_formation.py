"""Squad's ``graph`` and ``swarm`` tools on the real SDK with a scripted model: nesting, joins, loops, workflow, sign-off, resume."""

from __future__ import annotations

import asyncio
from collections import Counter, defaultdict
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Iterator
import json
import re
from pathlib import Path
from typing import Any, override

import pytest
from strands import Agent, ModelRetryStrategy, tool
from strands.models import Model
from strands.session import SnapshotSessionManager
from strands.storage import InMemoryStorage
from strands.types.streaming import StreamEvent
from strands.vended_tools import make_handoff_to_user

from agent.api.core.formation import Formation, JsonDict, SavedTeam, Step, design_problem, make_team_tools

_NAME = re.compile(r"You are (\w+)\.")


def _call(tool_use_id: str, name: str, tool_input: dict[str, Any]) -> Iterator[StreamEvent]:
    yield {"messageStart": {"role": "assistant"}}
    yield {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": tool_use_id, "name": name}}}}
    yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps(tool_input)}}}}
    yield {"contentBlockStop": {"contentBlockIndex": 0}}
    yield {"messageStop": {"stopReason": "tool_use"}}


def _say(text: str) -> Iterator[StreamEvent]:
    yield {"messageStart": {"role": "assistant"}}
    yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": text}}}
    yield {"contentBlockStop": {"contentBlockIndex": 0}}
    yield {"messageStop": {"stopReason": "end_turn"}}


Script = Callable[[str, int, str], Iterator[StreamEvent]]


class Scripted(Model):
    """Answers for each agent (named by its prompt's "You are <name>.") from ``script(name, turn, last message)``."""

    def __init__(self, script: Script) -> None:
        self.script, self.order, self.seen, self.tools = script, list[str](), defaultdict[str, str](str), dict[str, set[str]]()
        self.runs: Counter[str] = Counter()

    @override
    def update_config(self, **model_config: Any) -> None:
        del model_config

    @override
    def get_config(self) -> dict[str, Any]:
        return {"model_id": "scripted"}

    @override
    async def structured_output(
        self, output_model: Any, prompt: Any, system_prompt: Any = None, **kwargs: Any
    ) -> AsyncGenerator[dict[str, Any], None]:
        raise NotImplementedError
        yield {}

    @override
    async def stream(
        self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncIterator[StreamEvent]:
        match = _NAME.search(system_prompt or "")
        name = match.group(1) if match else "?"
        self.runs[name] += 1
        self.order.append(name)
        self.seen[name] += json.dumps(messages)
        self.tools[name] = {spec["name"] for spec in tool_specs or ()}
        for event in self.script(name, self.runs[name], json.dumps(messages[-1])):
            await asyncio.sleep(0)
            yield event


@tool
def lookup(question: str) -> str:
    """Look something up.

    Args:
        question: The question.
    """
    return f"RESULT {question}"


class AnyFailure(ModelRetryStrategy):
    @override
    def is_retryable(self, exception: Exception) -> bool:
        return True


class Bench:
    """A lead with ``graph`` and ``swarm`` whose session, unfinished team and events outlive it, as a run's do."""

    def __init__(self, model: Scripted, records: Path) -> None:
        self.model, self.records, self.storage, self.closed = model, records, InMemoryStorage(), 0
        self.saved: SavedTeam | None = None
        self.events: list[JsonDict] = []
        #: What the lead streamed of its team, which is what its chat gets, and the tool's result.
        self.streamed: list[object] = []

    def _stream(self, **event: Any) -> None:
        if "tool_stream_event" in event:
            self.streamed.append(event["tool_stream_event"]["data"])

    async def _save(self, team: SavedTeam | None) -> None:
        self.saved = None if team is None else team.model_copy(deep=True)

    def problem(self, steps: list[Step]) -> str | None:
        return None

    def close(self) -> None:
        self.closed += 1

    def build(self, step: Step) -> Agent:
        tools = {"lookup": lookup, "ask_user": make_handoff_to_user(name="ask_user")}
        return Agent(name=step.name, description=step.description, model=self.model, system_prompt=step.system_prompt,
                     tools=[tools[name] for name in step.tools], callback_handler=None, retry_strategy=AnyFailure())

    def lead(self) -> Agent:
        teams = make_team_tools(
            crew=lambda: self, records=self.records,
            session=lambda: SnapshotSessionManager("run", storage=self.storage),
            load=lambda: self.saved, save=self._save,
            record=lambda _team, event: self.events.append(event), finished=lambda: "Made: everything.",
        )
        return Agent(model=self.model, system_prompt="You are lead.", tools=[*teams],
                     callback_handler=self._stream,
                     session_manager=SnapshotSessionManager("run", storage=self.storage), agent_id="lead")

    def kinds(self, kind: str) -> list[JsonDict]:
        found: list[JsonDict] = []

        def walk(value: object) -> None:
            if isinstance(value, dict):
                if value.get("type") == kind:
                    found.append(value)
                walk(value.get("event"))

        for event in self.events:
            walk(event)
        return found


def step(name: str, **fields: Any) -> dict[str, Any]:
    return {"name": name, "system_prompt": f"You are {name}.", "user_prompt": f"ASSIGN-{name}", **fields}


def link(source: str, target: str, when: str = "") -> dict[str, str]:
    return {"from_step": source, "to_step": target, "when_output_contains": when}


NESTED: dict[str, Any] = {"task": "THE TASK", "start": "main", "formations": [
    {"name": "main", "kind": "graph",
     "steps": [step("scope"), {"name": "research", "formation": "research"}, step("check"),
               step("report"), step("podcast"), step("final")],
     "connections": [link("scope", "research"), link("research", "check"), link("check", "research", "SEND BACK"),
                     link("check", "report", "PASSED"), link("check", "podcast", "PASSED"),
                     link("report", "final"), link("podcast", "final")]},
    {"name": "research", "kind": "graph",
     "steps": [step("web", tools=["lookup"]), step("papers"), {"name": "debate", "formation": "debate"}, step("join")],
     "connections": [link("web", "join"), link("papers", "join"), link("debate", "join")]},
    {"name": "debate", "kind": "swarm", "steps": [step("pro"), step("con", tools=["ask_user"])]},
]}


def nested_script(name: str, turn: int, last: str) -> Iterator[StreamEvent]:
    if name == "lead":
        return _say("All done.") if "toolResult" in last else _call("t1", "graph", NESTED)
    if name == "web" and "toolResult" not in last:
        return _call(f"w{turn}", "lookup", {"question": "tides"})
    if name == "pro" and "toolResult" not in last:
        return _call(f"h{turn}", "handoff_to_agent", {"agent_name": "con", "message": "Your turn."})
    if name == "con" and turn == 1:
        return _call("q1", "ask_user", {"message": "Which coast?"})
    if name == "check":
        return _say("SEND BACK: name the source." if turn == 1 else "PASSED")
    return _say(f"{name} finding {turn}.")


async def _answer(bench: Bench, question: Any, answer: str) -> Any:
    """The user's answer reaches a new lead: the server restarted while it waited."""
    return await bench.lead().invoke_async([{"interruptResponse": {"interruptId": question.id, "response": answer}}])


@pytest.mark.asyncio
async def test_a_nested_team_joins_loops_hands_off_and_asks_across_a_restart(tmp_path: Path) -> None:
    model = Scripted(nested_script)
    bench = Bench(model, tmp_path)
    paused = await bench.lead().invoke_async("Go.")
    assert paused.stop_reason == "interrupt"
    assert [item.reason for item in paused.interrupts or ()] == ["Which coast?"]
    done = await _answer(bench, (paused.interrupts or [])[0], "West.")
    assert done.stop_reason == "end_turn" and bench.saved is None

    # The question's answer reached the deepest agent, and nothing that had finished ran again for it.
    assert "West." in model.seen["con"]
    assert model.runs["scope"] == 1 and model.runs["report"] == 1 and model.runs["podcast"] == 1 and model.runs["final"] == 1
    # The check sent the research back once; its agents started anew, as in the docs.
    assert model.runs["check"] == 2 and model.runs["join"] == 2
    assert "ASSIGN-web" not in model.seen["join"]
    assert "name the source" in model.seen["papers"]
    # Joins wait for every step before them, and each agent reads its assignment and the task.
    assert model.order.index("final") > max(model.order.index("report"), model.order.index("podcast"))
    assert "ASSIGN-final" in model.seen["final"] and "THE TASK" in model.seen["final"]
    # Its own part is the last thing it reads.
    assert model.seen["final"].rindex("ASSIGN-final") > model.seen["final"].rindex("THE TASK")
    assert "report finding 1." in model.seen["final"] and "podcast finding 1." in model.seen["final"]
    assert "Made: everything." in model.seen["lead"]

    # Every level reported its planned steps before its work, and the handoff carries its message.
    planned = bench.events[:3]
    assert [event["type"] for event in planned] == ["formation_planned"] * 3
    assert [event["path"] for event in planned] == [[], ["research"], ["research", "debate"]]
    assert {event["message"] for event in bench.kinds("multiagent_handoff") if event["message"]} == {"Your turn."}
    # The lead's own stream had the steps, and none of its agents' words or tool results.
    streamed = json.dumps([event for event in bench.streamed if isinstance(event, dict) and "type" in event])
    assert "multiagent_node_start" in streamed and "multiagent_handoff" in streamed
    assert "RESULT tides" not in streamed and "report finding" not in streamed
    # A tool call reaches the record once with its input, and its result.
    text = json.dumps(bench.events)
    assert "RESULT tides" in text and text.count("ASSIGN-web") == 2  # planned again after the restart


WORKFLOW: dict[str, Any] = {"task": "T", "start": "wf", "formations": [
    {"name": "wf", "kind": "workflow",
     "steps": [step("collect"), step("review"), step("release", sign_off=True, description="Files the return."), step("file")],
     "connections": [link("review", "collect", "SEND BACK")]}]}


def workflow_script(name: str, turn: int, last: str) -> Iterator[StreamEvent]:
    if name == "lead":
        return _say("Done.") if "toolResult" in last else _call("t1", "graph", WORKFLOW)
    if name == "review":
        return _say("SEND BACK" if turn == 1 else "Correct.")
    return _say(f"{name} done.")


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["yes", "no"])
async def test_a_workflow_keeps_its_order_and_stops_on_a_refused_sign_off(answer: str, tmp_path: Path) -> None:
    model = Scripted(workflow_script)
    bench = Bench(model, tmp_path)
    paused = await bench.lead().invoke_async("Go.")
    assert [item.reason for item in paused.interrupts or ()] == ['Approve "release"? Files the return.']
    assert model.order == ["lead", "collect", "review", "collect", "review"]
    done = await _answer(bench, (paused.interrupts or [])[0], answer)
    assert done.stop_reason == "end_turn" and bench.saved is None
    assert model.order[5:] == (["release", "file", "lead"] if answer == "yes" else ["lead"])
    signed = bench.kinds("sign_off")
    assert [(event["node_id"], event["approved"], event["answer"]) for event in signed] == [("release", answer == "yes", answer)]
    assert all(event["at"] for event in [*signed, *bench.kinds("multiagent_node_start"), *bench.kinds("multiagent_node_stop")])
    if answer == "no":
        assert "did not approve release" in model.seen["lead"]
    # The workflow's record holds every step's result, each check and the sign-off, with their times, and nothing twice.
    record = (tmp_path / "wf.md").read_text(encoding="utf-8")
    ran = ["collect", "review", "collect", "review", "Sign-off for release", *(["release", "file"] if answer == "yes" else [])]
    assert re.findall(r"^## (.+)$", record, re.MULTILINE) == ran
    assert "SEND BACK" in record and "Correct." in record
    assert f"{'Approved' if answer == 'yes' else 'Not approved'} 20" in record
    assert record.count("Started 20") == record.count("Finished 20") == len(ran) - 1
    # The agents' tools were held open while the team worked, and let go each time it paused or ended.
    assert bench.closed == 2


@pytest.mark.asyncio
async def test_a_step_work_comes_back_to_asks_for_its_sign_off_each_time(tmp_path: Path) -> None:
    design = {"task": "T", "start": "wf", "formations": [
        {"name": "wf", "kind": "workflow", "steps": [step("draft", sign_off=True), step("review")],
         "connections": [link("review", "draft", "SEND BACK")]}]}

    def script(name: str, turn: int, last: str) -> Iterator[StreamEvent]:
        if name == "lead":
            return _say("Done.") if "toolResult" in last else _call("t1", "graph", design)
        return _say("SEND BACK" if name == "review" and turn == 1 else f"{name} done.")

    model = Scripted(script)
    bench = Bench(model, tmp_path)
    result = await bench.lead().invoke_async("Go.")
    for _ in range(2):
        assert result.stop_reason == "interrupt"
        result = await _answer(bench, (result.interrupts or [])[-1], "yes")
    assert result.stop_reason == "end_turn"
    assert model.runs["draft"] == 2 and len(bench.kinds("sign_off")) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(("stops_in", "formations", "runs"), [
    (("late", 1), [
        {"name": "main", "kind": "graph", "steps": [step("first"), {"name": "inner", "formation": "inner"}, step("last")],
         "connections": [link("first", "inner"), link("inner", "last")]},
        {"name": "inner", "kind": "graph", "steps": [step("early"), step("late")], "connections": [link("early", "late")]},
    ], {"first": 1, "early": 1, "late": 2, "last": 1}),
    (("draft", 2), [
        {"name": "main", "kind": "graph", "steps": [step("plan"), step("draft"), step("check"), step("last")],
         "connections": [link("plan", "draft"), link("draft", "check"), link("check", "draft", "SEND BACK"),
                         link("check", "last", "PASSED")]},
    ], {"plan": 1, "draft": 3, "check": 2, "last": 1}),
], ids=["nested", "sent back"])
async def test_a_stopped_team_continues_with_the_step_it_was_in(
    stops_in: tuple[str, int], formations: list[dict[str, Any]], runs: dict[str, int], tmp_path: Path,
) -> None:
    design = {"task": "T", "start": "main", "formations": formations}
    gate = asyncio.Event()

    def script(name: str, turn: int, last: str) -> Iterator[StreamEvent]:
        if name == "lead":
            return _say("Done.") if "toolResult" in last else _call(f"t{turn}", "graph", design if turn == 1 else {})
        if name == "check":
            return _say("SEND BACK" if turn == 1 else "PASSED")
        return _say(f"{name} done.")

    class Hangs(Scripted):
        @override
        async def stream(self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None,
                         **kwargs: Any) -> AsyncIterator[StreamEvent]:
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                if (self.order[-1], self.runs[self.order[-1]]) == stops_in:
                    gate.set()
                    await asyncio.sleep(3600)
                yield event

    model = Hangs(script)
    bench = Bench(model, tmp_path)
    run = asyncio.create_task(bench.lead().invoke_async("Go."))
    await gate.wait()
    run.cancel()
    await asyncio.gather(run, return_exceptions=True)
    assert bench.saved is not None and bench.saved.id == "t1"
    await bench.lead().invoke_async("Continue.")
    assert bench.saved is None
    assert {name: model.runs[name] for name in runs} == runs


def _design(*steps: dict[str, Any], kind: str = "graph", connections: list[dict[str, str]] | None = None) -> list[Formation]:
    return [Formation.model_validate({"name": "main", "kind": kind, "steps": list(steps), "connections": connections or []})]


def test_a_design_that_cannot_run_says_what_is_wrong() -> None:
    assert design_problem([Formation.model_validate(item) for item in NESTED["formations"]], "main") is None
    assert design_problem([Formation.model_validate(item) for item in WORKFLOW["formations"]], "wf") is None
    cases = [
        (_design(step("a"), step("a")), "own name"),
        (_design(step("a b")), "not a name"),
        (_design({"name": "a", "system_prompt": "You are a."}), "user_prompt"),
        (_design(step("a"), connections=[link("a", "b")]), "doesn't have both"),
        (_design(step("a"), step("b"), connections=[link("a", "b"), link("b", "a")]), "say when"),
        (_design(step("a"), step("b"), kind="workflow", connections=[link("a", "b")]), "already run in order"),
        (_design(step("a"), step("b"), kind="swarm", connections=[link("a", "b")]), "swarm"),
        (_design({"name": "a", "formation": "main"}), "exactly one other"),
        (_design(), "no steps"),
    ]
    for design, expected in cases:
        assert expected in (design_problem(design, "main") or ""), expected


@pytest.mark.asyncio
async def test_the_swarm_tool_runs_one_swarm_whose_agents_hand_off(tmp_path: Path) -> None:
    agents = [step("finder", description="Finds sources."), step("checker", description="Checks them.", sign_off=True)]

    def script(name: str, turn: int, last: str) -> Iterator[StreamEvent]:
        if name == "lead":
            return _say("Done.") if "toolResult" in last else _call(
                "t1", "swarm", {"task": "THE TASK", "name": "desk", "agents": agents})
        if name == "finder" and "toolResult" not in last:
            return _call("h1", "handoff_to_agent", {"agent_name": "checker", "message": "Check this."})
        return _say(f"{name} done.")

    model = Scripted(script)
    bench = Bench(model, tmp_path)
    paused = await bench.lead().invoke_async("Go.")
    assert [item.reason for item in paused.interrupts or ()] == ['Approve "checker"? Checks them.']
    done = await _answer(bench, (paused.interrupts or [])[0], "yes")
    assert done.stop_reason == "end_turn" and bench.saved is None
    assert [name for name in model.order if name != "lead"][-1] == "checker" and model.runs["checker"] == 1
    assert "ASSIGN-checker" in model.seen["checker"] and "THE TASK" in model.seen["checker"]
    assert "checker done." in model.seen["lead"] and "Made: everything." in model.seen["lead"]
    assert [(event["name"], event["kind"]) for event in bench.kinds("formation_planned")][0] == ("desk", "swarm")
    # An agent of a team hands off; it has no team tool of its own.
    assert model.tools["finder"] == {"handoff_to_agent"} and {"graph", "swarm"} <= model.tools["lead"]


def _graph(*steps: dict[str, Any], links: list[dict[str, str]], nested: dict[str, Any] | None = None) -> dict[str, Any]:
    main = {"name": "main", "kind": "graph", "steps": list(steps), "connections": links}
    return {"task": "THE TASK", "start": "main", "formations": [main, *([nested] if nested is not None else [])]}


@pytest.mark.asyncio
@pytest.mark.parametrize(("design", "says", "order"), [
    # The words are found anywhere, in capitals or not; without them nothing follows.
    (_graph(step("a"), step("b"), links=[link("a", "b", "pass")]), {"a": "It did NOT PASS."}, "a b"),
    (_graph(step("a"), step("b"), links=[link("a", "b", "pass")]), {"a": "No."}, "a"),
    # Where branches meet, `all` waits for the one that never ran.
    (_graph(step("a"), step("x"), step("y"), step("end", starts_after="any"), links=[
        link("a", "x", "GO_X"), link("a", "y", "GO_Y"), link("x", "end"), link("y", "end")]), {"a": "GO_X"}, "a x end"),
    (_graph(step("a"), step("x"), step("y"), step("end"), links=[
        link("a", "x", "GO_X"), link("a", "y", "GO_Y"), link("x", "end"), link("y", "end")]), {"a": "GO_X"}, "a x"),
    # With `any`, a step runs again when another before it finishes.
    (_graph(step("a"), step("b"), step("end", starts_after="any"), links=[link("a", "b"), link("a", "end"), link("b", "end")]),
     {}, "a b end end"),
], ids=["words", "no words", "branches any", "branches all", "any again"])
async def test_what_the_graph_skill_says_about_connections(
    design: dict[str, Any], says: dict[str, str], order: str, tmp_path: Path
) -> None:
    def script(name: str, turn: int, last: str) -> Iterator[StreamEvent]:
        if name == "lead":
            return _say("Done.") if "toolResult" in last else _call("t1", "graph", design)
        return _say(says.get(name, f"{name} done."))

    model = Scripted(script)
    await Bench(model, tmp_path).lead().invoke_async("Go.")
    assert sorted(model.order[1:-1]) == sorted(order.split())


@pytest.mark.asyncio
async def test_work_sent_back_to_a_nested_graph_is_all_new_when_the_check_reads_it(tmp_path: Path) -> None:
    part = {"name": "part", "kind": "graph", "steps": [step("a"), step("b"), step("c"), step("d")],
            "connections": [link("a", "b"), link("b", "c"), link("a", "d")]}
    design = _graph({"name": "work", "formation": "part"}, step("check"),
                    links=[link("work", "check"), link("check", "work", "SEND_BACK")], nested=part)
    read: list[str] = []

    def script(name: str, turn: int, last: str) -> Iterator[StreamEvent]:
        if name == "lead":
            return _say("Done.") if "toolResult" in last else _call("t1", "graph", design)
        if name == "check":
            read.append(last)
            return _say("SEND_BACK" if turn == 1 else "Fine.")
        return _say(f"{name} round {turn}.")

    model = Scripted(script)
    await Bench(model, tmp_path).lead().invoke_async("Go.")
    assert model.runs["check"] == 2 and "round 1" not in read[1]
    assert all(f"{name} round 2." in read[1] for name in "abcd")


@pytest.mark.asyncio
async def test_a_swarm_out_of_turns_says_so_and_stops_what_waits_for_it(tmp_path: Path) -> None:
    desk = {"name": "desk", "kind": "swarm", "steps": [step("one"), step("two")]}
    design = _graph({"name": "talk", "formation": "desk"}, step("after"), links=[link("talk", "after")], nested=desk)

    def script(name: str, turn: int, last: str) -> Iterator[StreamEvent]:
        if name == "lead":
            return _say("Done.") if "toolResult" in last else _call("t1", "graph", design)
        if "toolResult" in last:
            return _say("Handed on.")
        return _call(f"{name}{turn}", "handoff_to_agent", {"agent_name": "two" if name == "one" else "one", "message": "You."})

    model = Scripted(script)
    bench = Bench(model, tmp_path)
    await bench.lead().invoke_async("Go.")
    assert model.runs["after"] == 0 and len(bench.kinds("multiagent_node_start")) == 21
    assert "The team stopped before it was finished" in model.seen["lead"]
