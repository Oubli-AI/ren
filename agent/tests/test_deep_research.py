"""Offline tests for Squad's runs: the lead on the panel's runtime, its teams, the kept events and the files.

The lead and its team run on ``ScriptedModel``, a Strands ``Model`` that calls ``graph`` where a real lead would, so
nothing leaves the machine. The teams run on Strands' own ``Graph`` and ``Swarm``.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Iterator
from datetime import timedelta
import io
import json
from pathlib import Path
import re
import threading
from typing import Any, override

import deepgram
from fastapi import FastAPI
import httpx
from mcp.types import Tool as MCPTool
from PIL import Image
import pytest
import pytest_asyncio
from strands import tool
from strands.models.model import Model
from strands.multiagent import Status
from strands.multiagent.base import MultiAgentResult, NodeResult
from strands.storage import InMemoryStorage
from strands.tools import ToolProvider
from strands.tools.mcp import MCPAgentTool, MCPClient
from strands.tools.mcp.mcp_types import MCPToolResult
from strands.tools.decorator import DecoratedFunctionTool
from strands.types.exceptions import ModelThrottledException, StorageError
from strands.types.streaming import StreamEvent
from strands.types.tools import AgentTool
from strands.vended_tools import graph, swarm
from strands.vended_tools.subagent import subagent
from strands_harness import HARNESS_CONTRACT

from agent.api.core import config as app_config
from agent.api.core import deep_research, formation, panel_storage, squad
from agent.api.core.deep_research_tools import deep_research_tools
from agent.api.core.panel_runtime import PanelRuntimeManager
from agent.api.endpoints import chat as chat_endpoints
from agent.api.endpoints import deep_research as deep_research_endpoints

_NODE_RE = re.compile(r"You are (\w+)\.")
_WORKSPACE_RE = re.compile(r"Every file of this run is in (\S+)\. Save")


def _node(name: str, **fields: Any) -> dict[str, Any]:
    role = {} if "agent_type" in fields else {"tools": []}
    return {"name": name, "instructions": f"You are {name}. Do {name}'s part.", **role, **fields}


def _edge(source: str, target: str) -> dict[str, str]:
    return {"from_node": source, "to_node": target}


#: The scripted lead's design: a researcher, then the writer of the report.
_DESIGN: dict[str, Any] = {
    "task": "Research and write.",
    "nodes": [_node("researcher", tools=["http_request"]), _node("writer", agent_type="report")],
    "edges": [_edge("researcher", "writer")]}


def _tool_use(tool_use_id: str, name: str, tool_input: dict[str, Any]) -> Iterator[StreamEvent]:
    yield {"messageStart": {"role": "assistant"}}
    yield {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": tool_use_id, "name": name}}}}
    yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps(tool_input)}}}}
    yield {"contentBlockStop": {"contentBlockIndex": 0}}
    yield {"messageStop": {"stopReason": "tool_use"}}


def _text(text: str) -> Iterator[StreamEvent]:
    yield {"messageStart": {"role": "assistant"}}
    yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"reasoningContent": {"text": "Thinking."}}}}
    yield {"contentBlockStop": {"contentBlockIndex": 0}}
    yield {"contentBlockDelta": {"contentBlockIndex": 1, "delta": {"text": text}}}
    yield {"contentBlockStop": {"contentBlockIndex": 1}}
    yield {"messageStop": {"stopReason": "end_turn"}}


class ScriptedModel(Model):
    """The lead forms one team of ``design``, then answers; the writer writes ``files``; every other agent answers."""

    def __init__(self, gate: asyncio.Event | None = None, *, design: dict[str, Any] | None = None,
                 files: dict[str, str] | None = None) -> None:
        self.gate = gate
        self.design = _DESIGN if design is None else design
        self.files = {"report.md": "# Findings\n\nIt works[1].\n"} if files is None else files
        self.nodes: list[str] = []
        self.lead_prompts: list[str] = []
        self.lead_messages = ""
        self.tools: dict[str, set[str]] = {}
        self.prompts: dict[str, str] = {}
        self.specs: dict[str, Any] = {}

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

    def judge(self, system_prompt: str, asked: str) -> tuple[str, dict[str, Any]] | None:
        """Strands' own risk check, which runs on the agent's model: no call is risky."""
        if system_prompt.startswith("You are a risk evaluator"):
            return "_RiskDecision", {"requires_approval": False, "reason": "harmless"}
        return None

    def lead(self, messages: Any, called: bool) -> Iterator[StreamEvent]:
        return _text("The run is done.") if called else _tool_use("team-1", "graph", self.design)

    @override
    async def stream(
        self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncIterator[StreamEvent]:
        if self.gate is not None:
            await self.gate.wait()
        names = {spec["name"] for spec in tool_specs or ()}
        if (judged := self.judge(system_prompt or "", json.dumps(messages))) is not None:
            for event in _tool_use("verdict-1", *judged):
                yield event
            return
        calls = [block["toolUse"]["name"] for message in messages if message["role"] == "assistant"
                 for block in message["content"] if "toolUse" in block]
        if "You are Squad's lead." in (system_prompt or ""):
            self.lead_prompts.append(system_prompt or "")
            self.lead_messages = json.dumps(messages)
            self.tools["lead"] = names
            self.specs = {spec["name"]: spec for spec in tool_specs or ()}
            events = self.lead(messages, "graph" in calls)
        else:
            found = _NODE_RE.search(system_prompt or "")
            name = found.group(1) if found else "agent"
            self.tools[name], self.prompts[name] = names, system_prompt or ""
            workspace = _WORKSPACE_RE.search(system_prompt or "")
            left = [*self.files.items()][len(calls):] if name == "writer" and workspace is not None else []
            if left and workspace is not None:
                events = _tool_use(f"write-{len(calls)}", "write",
                                   {"path": f"{workspace.group(1)}/{left[0][0]}", "content": left[0][1]})
            else:
                self.nodes.append(name)
                events = _text(f"{name} done.")
        for event in events:
            yield event


@pytest.fixture
def isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(panel_storage, "_storage", InMemoryStorage())
    monkeypatch.setattr(app_config, "RON_DEEP_RESEARCH_ARTIFACTS_DIR", tmp_path / "artifacts")
    monkeypatch.setattr(app_config, "RON_DEEP_RESEARCH_ENABLED", True)
    monkeypatch.setattr(deep_research, "_RUNS", {})
    # No tool server, and no browser window.
    monkeypatch.setattr(squad, "_clients", lambda _user_id: [])


def _use(monkeypatch: pytest.MonkeyPatch, model: Model) -> None:
    """Every run's lead and team on ``model``."""
    monkeypatch.setattr(chat_endpoints, "build_model", lambda *args, **kwargs: model)
    monkeypatch.setattr(squad, "build_model", lambda *args, **kwargs: model)
    monkeypatch.setattr(deep_research, "resolve_selection", lambda *args: ("gemini", "scripted"))


@pytest_asyncio.fixture
async def runtime(isolated: None) -> AsyncIterator[PanelRuntimeManager]:
    """The panel's runtime, as ``main.lifespan`` gives it to Squad."""
    manager = chat_endpoints.create_runtime_manager()
    deep_research.bind_runtime(manager)
    yield manager
    await deep_research.shutdown()
    await manager.shutdown()
    deep_research.bind_runtime(None)


@pytest.fixture
def scripted(monkeypatch: pytest.MonkeyPatch) -> ScriptedModel:
    model = ScriptedModel()
    _use(monkeypatch, model)
    return model


@tool
def computer_start_process(command: str) -> str:
    """Start a process on the workspace computer.

    Args:
        command: The command.
    """
    return command


class ComputerTools(ToolProvider):
    """The workspace computer's tools as an agent gets them from its ``MCPClient``."""

    async def load_tools(self, **kwargs: Any) -> list[AgentTool]:
        return [computer_start_process]

    def add_consumer(self, consumer_id: Any, **kwargs: Any) -> None:
        pass

    def remove_consumer(self, consumer_id: Any, **kwargs: Any) -> None:
        pass


@pytest.fixture
def computer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_config, "COMPUTER_MCP_URL", "http://computer:8080/computer/mcp")
    monkeypatch.setattr(app_config, "COMPUTER_MCP_TOKEN", "token")
    monkeypatch.setattr(squad, "computer_client", lambda *, wait=True: ComputerTools())
    # Connected, as the server's tool servers are once it has started: a team never waits on one.
    monkeypatch.setattr(squad, "mcp_client_connected", lambda client: True)


def _configure(monkeypatch: pytest.MonkeyPatch, *, on: bool) -> None:
    for name in ("COMPUTER_MCP_URL", "COMPUTER_MCP_TOKEN", "DEEPGRAM_API_KEY", "LIVEKIT_URL", "LIVEKIT_API_KEY",
                 "LIVEKIT_API_SECRET"):
        monkeypatch.setattr(app_config, name, "set" if on else "")


def test_an_outcome_that_needs_something_says_what(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure(monkeypatch, on=False)
    assert deep_research.available_outcomes() == ("report", "deck", "datagrid")
    status = asyncio.run(deep_research_endpoints.get_deep_research_status())
    assert status["outcomes"] == ["report", "deck", "datagrid"]
    assert status["unavailable"] == {
        "mobile_app": "Oubli's workspace computer isn't configured.", "web_app": "Oubli's workspace computer isn't configured.",
        "website": "Oubli's workspace computer isn't configured.", "podcast": "Needs a Deepgram key.",
        "round_table": "Needs a Deepgram key."}
    monkeypatch.setattr(app_config, "DEEPGRAM_API_KEY", "key")
    assert deep_research.unavailable_outcomes()["round_table"] == "Needs a LiveKit account."
    _configure(monkeypatch, on=True)
    assert deep_research.available_outcomes() == deep_research.VALID_OUTCOMES
    # The tool Oubli's agents start a run with names every outcome a run can make.
    start = deep_research_tools(user_id="u1")[0]
    listed = json.dumps(start.tool_spec["inputSchema"]["json"]["properties"]["outcomes"])
    assert all(f'"{outcome}"' in listed for outcome in deep_research.VALID_OUTCOMES)


@pytest.mark.asyncio
async def test_the_lead_can_only_design_and_its_agents_are_harness_agents(
    runtime: PanelRuntimeManager, scripted: ScriptedModel
) -> None:
    meta = await deep_research.start_run(user_id="u1", query="Grid storage", depth="high")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    # Run a team, see the tools there are, its skills, ask the user, and its memory.
    assert {"workflow", "graph", "swarm", "tool_catalog", "skills", "ask_user"} <= scripted.tools["lead"]
    # It has both helpers, like every agent, and nothing that does a team's work itself.
    assert {"subagent", "use_skill"} <= scripted.tools["lead"]
    # Strands' code tool, over the lead's own tools but its teams and its questions to the user.
    assert "programmatic_tool_caller" in scripted.tools["lead"]
    # The lead and its team choose background per call (Strands' agentic policy).
    assert "strands_manage_background_task" in scripted.tools["lead"]
    assert not {"shell", "read", "write", "edit", "http_request", "python_repl",
                "todo_write"} & scripted.tools["lead"]
    prompt = scripted.lead_prompts[0]
    assert all(f"<name>{name}</name>" in prompt for name in ("workflow", "graph", "swarm"))
    assert squad.LEAD_INSTRUCTIONS in prompt and "Research depth: high" in prompt and "The user chose: report." in prompt
    # It knows every output there is a role for, and which can't be made now and why.
    assert squad.OUTCOMES.keys() == set(deep_research.VALID_OUTCOMES)
    assert all(f"- {outcome}: {reason}" in prompt for outcome, reason in deep_research.unavailable_outcomes().items())
    for name, team in (("workflow", graph), ("swarm", swarm)):
        # Strands' own tool: its description, and every field it takes and no other.
        assert scripted.specs[name]["description"] == team.tool_spec["description"]
        schema, own = scripted.specs[name]["inputSchema"]["json"], team.tool_spec["inputSchema"]["json"]
        assert schema["properties"].keys() == own["properties"].keys()
        fields = schema["properties"]["nodes" if name == "workflow" else "agents"]["items"]["properties"]
        assert fields.keys() == {"name", "agent_type", "instructions", "tools"}
        roles, given = fields["agent_type"]["description"], fields["tools"]["items"]["enum"]
        assert all(f"- {outcome}: {squad.OUTCOMES[outcome]}" in roles for outcome in deep_research.available_outcomes())
        assert "- slidev: " in roles
        # Strands takes a team tool off the agents of the team it runs, so an agent is offered the others.
        assert {"http_request", "current_time"} <= {*given} and "use_skill" not in given
        assert {"workflow", "graph", "swarm"} - {*given} == {name}
    # Every agent has both helpers and the skills, the tools it was given and no others.
    assert scripted.tools["researcher"] == {
        "subagent", "use_skill", "skills", "python_repl", "todo_write", "http_request", "manage_background_task",
        "programmatic_tool_caller", "retrieve_context"}
    # The one that makes the report has the files, its format and its drawing tool.
    assert scripted.tools["writer"] == {"subagent", "use_skill", "skills", "python_repl", "todo_write", "shell", "read", "write",
                                        "edit", "render_workflow", "manage_background_task", "programmatic_tool_caller",
                                        "retrieve_context"}
    assert deep_research.OUTCOME_FILES["report"] in scripted.prompts["writer"]
    # Each agent is told to run a row of look-ups as one code-tool program, under Strands' own harness contract.
    assert all(squad.ONE_STEP in scripted.prompts[name] for name in ("researcher", "writer"))
    assert all(HARNESS_CONTRACT in scripted.prompts[name] for name in ("researcher", "writer"))
    assert HARNESS_CONTRACT in scripted.lead_prompts[0] and "one `programmatic_tool_caller` program" in scripted.lead_prompts[0]


@pytest.mark.asyncio
async def test_every_agents_subagent_is_strands_own_on_grok(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Researches(ScriptedModel):
        """The researcher asks its subagent once."""

        @override
        async def stream(self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None,
                         **kwargs: Any) -> AsyncIterator[StreamEvent]:
            if "You are researcher." in (system_prompt or "") and "toolResult" not in json.dumps(messages):
                self.subagent = next(spec for spec in tool_specs or () if spec["name"] == "subagent")
                for event in _tool_use("ask-1", "subagent", {"task": "How deep is it?"}):
                    yield event
                return
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    class Grok(ScriptedModel):
        """What the subagent runs on. It first asks for a helper of its own, which Strands refuses at ``max_depth``."""

        asked_helper = ""

        @override
        async def stream(self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None,
                         **kwargs: Any) -> AsyncIterator[StreamEvent]:
            if self.judge(system_prompt or "", "") is None:
                if "toolResult" not in json.dumps(messages):
                    for event in _tool_use("own-1", "subagent", {"task": "Ask someone else."}):
                        yield event
                    return
                self.asked_helper = json.dumps(messages[-1])
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    model, grok, asked = Researches(), Grok(), list[tuple[Any, ...]]()
    _use(monkeypatch, model)

    def build(*args: Any, **kwargs: Any) -> Model:
        asked.append((*args, kwargs))
        return grok

    monkeypatch.setattr(squad, "build_model", build)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    # xAI's own tools come with the model (``build_model``). The agent chooses only how hard it thinks.
    # Once each for the lead, a skill's helper of the lead's, and the team.
    assert [call[-1]["reasoning_effort"] for call in asked] == ["low", "medium", "high", "xhigh", None] * 3
    assert all(call[-1]["hosted_web_search"] for call in asked)
    assert {call[:-1] for call in asked} == {("xai", "grok-4.7")}
    assert {"http_request", "subagent", "python_repl"} <= grok.tools["agent"] and not {"graph", "swarm", "web_search"} & grok.tools["agent"]
    assert "Delegation depth limit reached (1 levels)" in grok.asked_helper
    assert model.subagent["description"] == subagent.tool_spec["description"]
    properties = model.subagent["inputSchema"]["json"]["properties"]
    assert set(properties) == {"task", "agent_type", "instructions"}
    assert properties["agent_type"]["enum"] == ["generalist", "low_effort", "medium_effort", "high_effort", "xhigh_effort"]


@pytest.mark.asyncio
async def test_a_team_does_not_start_without_the_grok_key(
    runtime: PanelRuntimeManager, scripted: ScriptedModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*args: Any, **kwargs: Any) -> Model:
        raise ValueError("XAI_API_KEY is not configured.")

    monkeypatch.setattr(squad, "build_model", refuse)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "failed" and "XAI_API_KEY is not configured." in str(run["error"]) and scripted.nodes == []


def _crew(model: Model) -> squad.SquadCrew:
    run = deep_research.Run(meta={
        "session_id": "dr-crew", "user_id": "u1", "query": "", "context": "", "title": "", "depth": "low",
        "outcomes": ["report"], "applications": {}, "status": "running", "active": True, "created_at": "", "updated_at": "",
        "completed_at": None, "selection": {"provider": None, "model_id": None, "reasoning_effort": None}, "error": None,
        "document_id": None})
    return squad.SquadCrew(run, model, [], squad.Saved(), [])


def test_the_lead_reads_every_tool_it_can_give(isolated: None) -> None:
    catalog = _crew(ScriptedModel()).catalog
    assert isinstance(catalog, DecoratedFunctionTool)
    listed = catalog()
    names = set(re.findall(r"^- (\S+): ", listed, re.MULTILINE))
    assert {"shell", "http_request", "vibe_create", "publish_to_library", "current_time",
            "pubmed_search"} <= names
    assert len(names) > 150 and not names & {*squad.NOT_FOR_AGENTS, "tool_catalog"}
    read = catalog(names=["current_time", "rss", "nothing"])
    assert "Input: " in read and "## rss\nCan't run now: " in read and "## nothing\nThere is no such tool." in read


@pytest.mark.asyncio
async def test_a_library_tool_comes_only_when_the_lead_gives_it_and_the_skills_come_with_every_agent(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    design = {"task": "t", "edges": [], "nodes": [
        _node("counter", tools=["current_time"]), _node("designer", tools=[]), _node("writer", agent_type="report")]}
    model = ScriptedModel(design=design)
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="EVs")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    assert model.tools["counter"] == {
        "subagent", "use_skill", "skills", "python_repl", "todo_write", "current_time", "manage_background_task",
        "programmatic_tool_caller", "retrieve_context"}
    assert model.tools["designer"] == {"subagent", "use_skill", "skills", "python_repl", "todo_write", "manage_background_task",
                                       "programmatic_tool_caller", "retrieve_context"}
    # The skills an agent sees are Oubli's library, not the lead's own on swarms.
    assert "<name>swarm</name>" not in model.prompts["designer"]


@pytest.mark.asyncio
async def test_a_design_that_cannot_be_built_goes_back_to_the_lead(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    def design(**fields: Any) -> dict[str, Any]:
        return {"task": "t", "nodes": [_node("one", **fields), _node("two")], "edges": []}

    class Corrects(ScriptedModel):
        """Each design is refused with the reason, until the last."""

        designs = [design(tools=["rss"]), design(agent_type="podcast"),
                   {**design(), "edges": [_edge("one", "two"), _edge("two", "one")]},
                   {**design(formation="desk")}, {**design(), "formations": [{"name": "desk", "kind": "swarm", "nodes": [_node("a")]}]},
                   _DESIGN]

        @override
        def lead(self, messages: Any, called: bool) -> Iterator[StreamEvent]:
            turn = sum("toolUse" in block for message in messages for block in message["content"])
            return (_tool_use(f"team-{turn}", "graph", self.designs[turn]) if turn < len(self.designs)
                    else _text("Done."))

    monkeypatch.setattr(app_config, "DEEPGRAM_API_KEY", "")
    model = Corrects()
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed" and model.nodes == ["researcher", "writer"]
    for reason in ("one has rss, which can't run now: ", "Unknown agent_type 'podcast'",
                   "goes back to an earlier node: set max_node_executions", "one: 'desk' isn't in formations",
                   "No step uses these formations: desk."):
        assert reason in model.lead_messages


@pytest.mark.asyncio
async def test_any_combination_of_outputs_each_with_its_own_agent(
    runtime: PanelRuntimeManager, computer: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    makers = ("report", "deck", "datagrid", "web_app", "website")
    design = {"task": "t", "nodes": [_node("researcher"), *(_node(f"{name}_maker", agent_type=name) for name in makers)],
              "edges": [_edge("researcher", f"{name}_maker") for name in makers]}
    model = ScriptedModel(design=design)
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="EVs", outcomes=[*makers])
    assert (meta["outcomes"], meta.get("outcome")) == ([*makers], "report")
    run = await _wait_until_done("u1", meta["session_id"])
    assert sorted(model.nodes) == sorted(["researcher", *(f"{name}_maker" for name in makers)])
    for outcome in ("report", "deck", "datagrid"):
        assert deep_research.OUTCOME_FILES[outcome] in model.prompts[f"{outcome}_maker"]
    for outcome in ("web_app", "website"):
        prompt = model.prompts[f"{outcome}_maker"]
        assert deep_research.BUILD_NOTES[outcome] in prompt
        assert "REN_USER_ID=u1 opencode run" in prompt and "--continue" in prompt
        assert {"computer_start_process", "register_application"} <= model.tools[f"{outcome}_maker"]
    # Nothing was made, so the run isn't finished: it waits for the user or the lead.
    assert run["status"] == "waiting"
    live = await deep_research.load_run("u1", meta["session_id"])
    assert live is not None
    for outcome in ("web_app", "website"):
        deep_research.keep_application(live, outcome, deep_research.Application(
            id=outcome, name="Tides", kind="web", location="http://localhost/tides", description="Tides.", created_at=1.0))
    workspace = deep_research.artifacts_dir(meta["session_id"])
    (workspace / "slides").mkdir()
    for name, text in (("report.md", "# R"), ("slides/index.html", "<html>"), ("grid.json", '{"title": "bad"}')):
        (workspace / name).write_text(text, encoding="utf-8")
    assert deep_research.missing_outcomes(live) == ["datagrid"]


def _chat(runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch) -> httpx.AsyncClient:
    """The page's own way to the run's conversation."""
    app = FastAPI()
    app.include_router(chat_endpoints.router)
    app.include_router(deep_research_endpoints.router)
    app.state.panel_runtime = runtime
    monkeypatch.setattr(chat_endpoints, "configured_providers", lambda: ("gemini",))
    monkeypatch.setattr(chat_endpoints, "chat_providers", lambda: ("gemini",))
    monkeypatch.setattr(chat_endpoints, "provider_api_key", lambda _provider: "key")
    transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 52100))
    return httpx.AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_the_lead_asks_and_the_answer_starts_its_team_and_a_follow_up_goes_on(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Asks(ScriptedModel):
        @override
        def lead(self, messages: Any, called: bool) -> Iterator[StreamEvent]:
            if not any("toolUse" in block for message in messages for block in message["content"]):
                return _tool_use("ask-1", "ask_user", {"message": "Which country?"})
            return super().lead(messages, called)

    model = Asks()
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    session_id = meta["session_id"]
    run = await _wait_until_done("u1", session_id)
    assert run["status"] == "waiting" and model.nodes == []
    async with _chat(runtime, monkeypatch) as client:
        session = (await client.get(f"/sessions/{session_id}", params={"user_id": "u1"})).json()
        question = session["interrupts"][0]
        assert "Which country?" in json.dumps(question)
        body = {"message": "", "user_id": "u1", "session_id": session_id, "destination": "squad"}
        answered = await client.post("/chat", json={**body, "action": "interrupt_response", "interrupt_responses": [
            {"interruptId": question["id"], "response": "Spain"}]})
        assert answered.status_code == 200, answered.text
        run = await _wait_until_done("u1", session_id)
        assert run["status"] == "completed" and model.nodes == ["researcher", "writer"]
        assert "Spain" in model.lead_messages
        # The page chat sends its own browser and device; the run keeps the model it was started with.
        followed = await client.post("/chat", json={**body, "message": "Make it shorter.", "browser": "cloud"})
        assert followed.status_code == 200 and "The run is done." in followed.text
        assert "Make it shorter." in model.lead_messages
        unknown = await client.post("/chat", json={**body, "session_id": "dr-none", "message": "Hello"})
        assert unknown.status_code == 404


def test_the_web_tools_are_the_documented_mcp_servers(monkeypatch: pytest.MonkeyPatch) -> None:
    from agent.api.core import web_tools

    for name in ("QUICKWIT_URL", "ASTA_MCP_URL"):
        monkeypatch.setattr(app_config, name, "")
    assert web_tools.hosted_web_mcp_servers() == {}
    monkeypatch.setattr(app_config, "QUICKWIT_URL", "http://quickwit:7280")
    assert web_tools.hosted_web_mcp_servers() == {
        "quickwit": {"url": "http://quickwit:7280/mcp"},
    }


@pytest.mark.asyncio
async def test_a_build_outcome_needs_the_computer_a_mobile_app_an_account_and_the_run_keeps_its_app(
    runtime: PanelRuntimeManager, scripted: ScriptedModel, computer: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValueError, match="Sign in to Oubli"):
        await deep_research.start_run(user_id="u1", query="A tide-table app", outcomes=["mobile_app"])
    meta = await deep_research.start_run(user_id="6f1c2d3e-4a5b-4c6d-8e7f-90a1b2c3d4e5", query="A tide-table app",
                                         depth="fast", outcomes=["report", "mobile_app"])
    run = await deep_research.load_run(meta["user_id"], meta["session_id"])
    assert run is not None
    app = deep_research.Application(id="app-1", name="Tides", kind="android",
                                    location="/config/workspace/tides/app-debug.apk", description="Tide tables.",
                                    created_at=1.0)
    deep_research.keep_application(run, "mobile_app", app)
    assert meta["applications"] == {"mobile_app": app.model_dump()} and meta.get("application") == app.model_dump()
    assert deep_research.made(run, "mobile_app")
    await deep_research.cancel_run(user_id=meta["user_id"], session_id=meta["session_id"])
    monkeypatch.setattr(app_config, "COMPUTER_MCP_URL", "")
    with pytest.raises(ValueError, match="workspace computer"):
        await deep_research.start_run(user_id="u1", query="A tide-table app", outcomes=["report", "web_app"])


class FailsOnceModel(ScriptedModel):
    """The lead's model calls after its team fail, as a provider's 503 would, until a fresh lead makes one."""

    failures = 0

    @override
    async def stream(
        self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncIterator[StreamEvent]:
        told = "stopped" in json.dumps(messages[-1]) or "503" in json.dumps(messages)
        if "graph" in {spec["name"] for spec in tool_specs or ()} and self.nodes and not told:
            self.failures += 1
            raise RuntimeError("503 Service Unavailable")
        async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
            yield event


@pytest.fixture
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    """Strands' own waits between tries, without the waiting."""
    async def no_wait(_delay: float, _cancel_signal: object) -> None:
        return None

    monkeypatch.setattr("strands.event_loop._retry._wait_for_retry_delay", no_wait)


@pytest.mark.asyncio
async def test_a_model_failure_restarts_the_lead_on_the_same_conversation(
    runtime: PanelRuntimeManager, quick: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = FailsOnceModel()
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage", depth="fast")
    run = await _wait_until_done("u1", meta["session_id"])
    session = await runtime.get("u1", meta["session_id"])
    assert session is not None and session.recoveries == 1 and model.failures
    # The team ran once: the fresh lead restored its result from the session and went on from there.
    assert run["status"] == "completed" and model.nodes == ["researcher", "writer"]


@pytest.mark.asyncio
async def test_a_spreadsheet_run_gives_its_grid_and_opens_as_a_document(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    design = json.loads(json.dumps(_DESIGN))
    design["nodes"][1]["agent_type"] = "datagrid"
    _use(monkeypatch, ScriptedModel(design=design, files={}))
    meta = await deep_research.start_run(user_id="u1", query="EV range by model", depth="fast", outcomes=["datagrid"])
    session_id = meta["session_id"]
    run = await _wait_until_done("u1", session_id)
    assert run["status"] == "waiting" and run["grid_json"] == ""
    assert await deep_research.report_document(user_id="u1", session_id=session_id) is None
    grid = {"title": "EV range", "sheets": [
        {"name": "Models", "rows": [["Model", "Range (km)", "Price (USD)", "USD per km", "Source"],
                                    ["Atlas", 520, 41000, "=C2/B2", "[1]"]], "formats": {"D": "$#,##0.00"}},
        {"name": "Sources", "rows": [["Number", "Title", "URL"], [1, "Atlas specifications", "https://example.com/atlas"]]},
    ]}
    (deep_research.artifacts_dir(session_id) / "grid.json").write_text(json.dumps(grid), encoding="utf-8")
    run = await deep_research.get_run(user_id="u1", session_id=session_id)
    assert run is not None and json.loads(str(run["grid_json"])) == grid
    document = await deep_research.report_document(user_id="u1", session_id=session_id)
    assert document is not None and document["title"] == "EV range"
    content = str(document["content"])
    assert content.startswith('<grid-block data-grid="{&quot;title&quot;: &quot;EV range&quot;')
    assert "<caption>Models</caption>" in content and "<th>Range (km)</th>" in content and "<td>=C2/B2</td>" in content
    await deep_research.set_report_document(user_id="u1", session_id=session_id, document_id="d-1", sheet=True)
    # Beside a report, the spreadsheet is a Document of its own.
    live = await deep_research.load_run("u1", session_id)
    assert live is not None and live.meta["document_id"] == "d-1"
    deep_research.add_outcome(live, "report")
    (deep_research.artifacts_dir(session_id) / "report.md").write_text("# Range\n\nText.\n", encoding="utf-8")
    await deep_research.set_report_document(user_id="u1", session_id=session_id, document_id="d-2", sheet=True)
    both = [await deep_research.report_document(user_id="u1", session_id=session_id, sheet=sheet) for sheet in (False, True)]
    assert [(one["title"], one["document_id"]) for one in both if one] == [("Range", "d-1"), ("EV range", "d-2")]
    (deep_research.artifacts_dir(session_id) / "grid.json").write_text("{not json", encoding="utf-8")
    assert await deep_research.report_document(user_id="u1", session_id=session_id, sheet=True) is None


@pytest.mark.asyncio
async def test_the_report_becomes_document_html_with_workflow_blocks_and_inline_figures(
    runtime: PanelRuntimeManager, scripted: ScriptedModel
) -> None:
    meta = await deep_research.start_run(user_id="u1", query="Grid storage", depth="fast")
    session_id = meta["session_id"]
    await _wait_until_done("u1", session_id)
    workspace = deep_research.artifacts_dir(session_id)
    (workspace / "figures").mkdir()
    Image.new("RGB", (3200, 1000), (85, 67, 255)).save(workspace / "figures" / "cost.png")
    workflow = {"title": "Permitting", "steps": [{"id": "a", "label": "Apply"}, {"id": "b", "label": "Approve"}]}
    (workspace / "report.md").write_text(
        "# Grid storage costs\n\nCosts fell[1].\n\n![Cost per kWh](figures/cost.png)\n\n```workflow\n"
        + json.dumps(workflow) + "\n```\n\n```embeds\n[YouTube: Tour](https://www.youtube.com/watch?v=dQw4w9WgXcQ)\n```\n",
        encoding="utf-8",
    )
    document = await deep_research.report_document(user_id="u1", session_id=session_id)
    assert document is not None and document["title"] == "Grid storage costs" and document["document_id"] is None
    content = str(document["content"])
    assert content.startswith("<p>Costs fell[1].</p>")
    figure = re.search(r'<img src="data:image/webp;base64,([^"]+)"', content)
    assert figure is not None
    with Image.open(io.BytesIO(base64.b64decode(figure.group(1)))) as image:
        assert (image.format, image.size) == ("WEBP", (1600, 500))
    assert '<workflow-block data-id="' in content and 'data-title="Permitting"' in content and "<li>Apply</li>" in content
    assert '<code class="language-embeds">' in content
    saved = await deep_research.set_report_document(user_id="u1", session_id=session_id, document_id="doc-1")
    assert saved is not None and saved["document_id"] == "doc-1"
    assert await deep_research.report_document(user_id="u2", session_id=session_id) is None


def test_filter_event_leaves_out_encrypted_reasoning() -> None:
    said = {"text": "Two bulges."}
    message = {"role": "assistant", "content": [{"reasoningContent": {"redactedContent": b"sealed"}}, said]}
    assert formation.filter_event({"message": message}) == {"message": {"role": "assistant", "content": [said]}}
    assert len(message["content"]) == 2


def test_filter_event_keeps_documented_fields_through_nested_streams() -> None:
    agent_text = {"data": "Hello", "delta": {"text": "Hello"}, "agent": object()}
    nested = {
        "type": "multiagent_node_stream",
        "node_id": "research_swarm",
        "event": {"type": "multiagent_node_stream", "node_id": "researcher", "event": agent_text},
    }
    assert formation.filter_event(nested) == {
        "type": "multiagent_node_stream",
        "node_id": "research_swarm",
        "event": {"type": "multiagent_node_stream", "node_id": "researcher", "event": {"data": "Hello"}},
    }
    sub = {
        "tool_stream_event": {
            "tool_use": {"toolUseId": "t1", "name": "subagent", "input": {"task": "x"}, "extra": 1},
            "data": {"reasoningText": "Hmm", "reasoning": True},
        }
    }
    # The call's input is in the agent's own message, once, not on every event it streams.
    assert formation.filter_event(sub) == {
        "tool_stream_event": {"tool_use": {"toolUseId": "t1", "name": "subagent"}, "data": {"reasoningText": "Hmm"}}
    }
    stop = {"type": "multiagent_node_stop", "node_id": "n",
            "node_result": NodeResult(result=Exception("boom"), status=Status.FAILED)}
    kept = formation.filter_event(stop)
    assert kept is not None and kept["node_result"] == {
        "status": "failed", "execution_time": 0, "accumulated_usage": {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0},
        "result": {"type": "exception", "message": "boom"}}
    result = {"type": "multiagent_result", "result": MultiAgentResult(status=Status.COMPLETED)}
    assert formation.filter_event(result) is None
    assert formation.filter_event({"init_event_loop": True}) is None
    assert formation.filter_event({"event": {"messageStart": {"role": "assistant"}}}) is None


def _inner_events(events: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    for event in events:
        current: Any = event
        while isinstance(current, dict):
            yield current
            current = current.get("event")


async def _wait_until_done(user_id: str, session_id: str) -> dict[str, object]:
    for _ in range(600):
        run = await deep_research.get_run(user_id=user_id, session_id=session_id)
        assert run is not None
        if not run["active"]:
            return run
        await asyncio.sleep(0.05)
    raise AssertionError("the run did not finish")


@pytest.mark.asyncio
async def test_a_run_keeps_its_teams_events_and_reopens_from_storage(
    runtime: PanelRuntimeManager, scripted: ScriptedModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    meta = await deep_research.start_run(user_id="u1", query="Surface codes vs qLDPC", depth="fast")
    session_id = meta["session_id"]
    run = await _wait_until_done("u1", session_id)
    assert run["status"] == "completed", run["error"]
    assert run["report_markdown"] == "# Findings\n\nIt works[1].\n" and run["files"] == ["report.md"]

    events = run["events"]
    assert isinstance(events, list)
    assert {event["tool_stream_event"]["tool_use"]["name"] for event in events} == {"graph"}
    team = [event["tool_stream_event"]["data"] for event in events]
    # The team's design with its first event, then each agent with its tool calls and their results.
    assert events[0]["tool_stream_event"]["tool_use"]["input"] == _DESIGN
    assert [event["node_id"] for event in team if event["type"] == "multiagent_node_start"] == ["researcher", "writer"]
    assert [event["node_id"] for event in team if event["type"] == "multiagent_node_stop"] == ["researcher", "writer"]
    flat = list(_inner_events(team))
    blocks = [block for event in flat if "message" in event and isinstance(event["message"], dict)
              for block in event["message"]["content"]]
    assert [block["toolUse"]["name"] for block in blocks if "toolUse" in block] == ["write"]
    assert [block["toolResult"]["status"] for block in blocks if "toolResult" in block] == ["success"]
    # The design is kept once, not with every event.
    assert sum("Do writer's part." in json.dumps(event) for event in events) == 1

    frames = [frame async for frame in deep_research.stream_events(user_id="u1", session_id=session_id, after=0)]
    assert len(frames) == len(events) + 1
    assert frames[0].startswith("id: 1\ndata: ")
    assert frames[-1].startswith("event: run\n")
    # The conversation is the chat's, in its own session; its stream has the team's steps, not every word of its agents.
    session = await runtime.get("u1", session_id)
    assert session is not None
    chat = [event async for event in session.events(run_id=session.run_id)]
    assert any(event["type"] == "text_delta" and "The run is done." in str(event["data"]) for event in chat)
    assert not any("writer done." in json.dumps(event) for event in chat if event["type"] == "text_delta")

    monkeypatch.setattr(deep_research, "_RUNS", {})
    reopened = await deep_research.get_run(user_id="u1", session_id=session_id)
    assert reopened is not None and reopened["events"] == json.loads(json.dumps(events, default=str))
    assert [listed["session_id"] for listed in await deep_research.list_runs(user_id="u1")] == [session_id]
    assert await deep_research.get_run(user_id="u2", session_id=session_id) is None

    assert await deep_research.delete_run(user_id="u1", session_id=session_id)
    assert await deep_research.get_run(user_id="u1", session_id=session_id) is None


class RefusingStorage(InMemoryStorage):
    """The bucket refusing a run's save, as Hugging Face's 429 did: while ``refusing``, a write of a run file waits
    for ``gate`` and then fails once."""

    def __init__(self) -> None:
        super().__init__()
        self.gate = asyncio.Event()
        self.refusing = False
        self.refused = 0

    @override
    async def write(self, key: str, data: bytes) -> None:
        if self.refusing and "deep_research/runs/" in key:
            _ = await self.gate.wait()
            self.refusing = False
            self.refused += 1
            raise StorageError(f"HF Bucket write failed for {key!r}")
        await super().write(key, data)


@pytest.mark.asyncio
async def test_a_refused_save_neither_holds_the_events_nor_fails_the_run(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage = RefusingStorage()
    monkeypatch.setattr(panel_storage, "_storage", storage)
    started = asyncio.Event()
    _use(monkeypatch, ScriptedModel(started))

    meta = await deep_research.start_run(user_id="u1", query="Surface codes vs qLDPC", depth="fast")
    session_id = meta["session_id"]
    started.set()
    seen = 0
    async with asyncio.timeout(10):
        async for _frame in deep_research.stream_events(user_id="u1", session_id=session_id):
            seen += 1
            # The team is under way: from its first event on, the bucket refuses.
            storage.refusing = True
            if seen > 8:
                break
    assert storage.refused == 0

    storage.gate.set()
    run = await _wait_until_done("u1", session_id)
    assert run["status"] == "completed", run["error"]
    live = await deep_research.load_run("u1", session_id)
    assert live is not None and live.saving is not None
    await live.saving
    assert storage.refused == 1

    monkeypatch.setattr(deep_research, "_RUNS", {})
    reopened = await deep_research.get_run(user_id="u1", session_id=session_id)
    assert reopened is not None and reopened["status"] == "completed"


@pytest.mark.asyncio
async def test_stopping_the_run_stops_its_team_and_the_user_can_go_on(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Holds(ScriptedModel):
        """The researcher is still working."""

        holding = asyncio.Event()

        @override
        async def stream(
            self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
        ) -> AsyncIterator[StreamEvent]:
            if "You are researcher." in (system_prompt or "") and not self.holding.is_set():
                self.holding.set()
                await asyncio.Event().wait()
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    model = Holds()
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Battery chemistry")
    session_id = meta["session_id"]
    async with asyncio.timeout(10):
        await model.holding.wait()
    cancelled = await deep_research.cancel_run(user_id="u1", session_id=session_id)
    assert cancelled is not None and cancelled["status"] == "cancelled" and not cancelled["active"]
    assert model.nodes == []


@pytest.mark.asyncio
async def test_a_restart_continues_the_lead_which_starts_its_team_again(
    isolated: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Stops(ScriptedModel):
        """The writer is working when the server stops; the restarted lead reads that its call was interrupted."""

        writing = asyncio.Event()

        @override
        def lead(self, messages: Any, called: bool) -> Iterator[StreamEvent]:
            interrupted = "Tool was interrupted." in json.dumps(messages[-1])
            return _tool_use("team-2", "graph", _DESIGN) if interrupted else super().lead(messages, called)

        @override
        async def stream(
            self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
        ) -> AsyncIterator[StreamEvent]:
            if "You are writer." in (system_prompt or "") and not self.writing.is_set():
                self.writing.set()
                await asyncio.Event().wait()
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    model = Stops()
    _use(monkeypatch, model)

    def start() -> PanelRuntimeManager:
        manager = PanelRuntimeManager(factory=chat_endpoints._create_runtime_agent, shutdown_timeout=0.5)
        deep_research.bind_runtime(manager)
        return manager

    manager = start()
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    session_id = meta["session_id"]
    async with asyncio.timeout(10):
        await model.writing.wait()
    await deep_research.shutdown()
    await manager.shutdown()

    monkeypatch.setattr(deep_research, "_RUNS", {})
    manager = start()
    assert [run["status"] for run in await deep_research.list_runs(user_id="u1")] == ["running"]
    run = await _wait_until_done("u1", session_id)
    assert run["status"] == "completed" and run["report_markdown"]
    # Strands keeps a team only while it waits for the user, so this one ran from its start.
    assert model.nodes == ["researcher", "researcher", "writer"]
    await manager.shutdown()
    deep_research.bind_runtime(None)


@pytest.mark.asyncio
async def test_endpoints_are_loopback_only_and_serve_the_workspace(isolated: None) -> None:
    app = FastAPI()
    app.include_router(deep_research_endpoints.router)
    remote = httpx.ASGITransport(app=app, client=("203.0.113.42", 52100))
    async with httpx.AsyncClient(transport=remote, base_url="http://test") as client:
        assert (await client.get("/deep-research/status")).status_code == 403

    workspace = deep_research.artifacts_dir("dr-files")
    (workspace / "slides").mkdir(parents=True)
    (workspace / "report.md").write_text("# Report\n", encoding="utf-8")
    (workspace / "slides" / "index.html").write_text("<html></html>", encoding="utf-8")
    (workspace.parent / "secret.txt").write_text("no", encoding="utf-8")

    local = httpx.ASGITransport(app=app, client=("127.0.0.1", 52100))
    async with httpx.AsyncClient(transport=local, base_url="http://test") as client:
        status = (await client.get("/deep-research/status")).json()
        assert set(status) == {"available", "default_selection", "depths", "outcomes", "unavailable", "live_rooms"}
        report = await client.get("/deep-research/runs/dr-files/artifacts/report.md")
        assert report.status_code == 200 and report.text == "# Report\n"
        assert (await client.get("/deep-research/runs/dr-files/artifacts/slides/")).text == "<html></html>"
        assert (await client.get("/deep-research/runs/dr-files/artifacts/%2E%2E/secret.txt")).status_code == 404
        download = await client.get("/deep-research/runs/dr-files/artifacts/report.md?download=true")
        assert download.headers["content-disposition"] == 'attachment; filename="report.md"'
        assert (await client.get("/deep-research/characters/maya.glb")).content.startswith(b"glTF")
        assert (await client.get("/deep-research/characters/fox.glb")).status_code == 404
        assert (await client.get("/deep-research/runs/dr-missing")).status_code == 404
        assert (await client.post("/deep-research/runs", json={"query": "  "})).status_code == 422
        assert (await client.post("/deep-research/runs", json={"query": "x", "depth": "bogus"})).status_code == 422
        assert (await client.get("/deep-research/runs/dr-missing/document")).status_code == 404
        assert (await client.post("/deep-research/runs/dr-missing/document", json={"document_id": "d"})).status_code == 404


@pytest.mark.asyncio
async def test_a_run_saved_before_the_levels_is_listed_and_opened(isolated: None) -> None:
    """A run.json as the earlier version saved it: an old depth, and no document_id."""
    legacy = {
        "session_id": "dr-legacy", "user_id": "u1", "query": "Grid bottlenecks", "context": "", "title": "Grid",
        "depth": "deep", "status": "failed", "active": False, "created_at": "2026-11-17T11:49:13+00:00",
        "updated_at": "2026-11-17T12:05:01+00:00", "completed_at": None,
        "selection": {"provider": "mistral", "model_id": "mistral-large-latest", "reasoning_effort": None},
        "error": "The server stopped during this run.",
    }
    storage = panel_storage.get_user_session_storage("u1")
    await storage.write("deep_research/runs/dr-legacy/run.json", json.dumps(legacy).encode())
    await storage.write("deep_research/runs/dr-legacy/events.json", b"[]")
    app = FastAPI()
    app.include_router(deep_research_endpoints.router)
    local = httpx.ASGITransport(app=app, client=("127.0.0.1", 52100))
    async with httpx.AsyncClient(transport=local, base_url="http://test") as client:
        listed = await client.get("/deep-research/runs", params={"user_id": "u1"})
        assert listed.status_code == 200
        assert [(run["depth"], run["document_id"], run["outcomes"], run["applications"])
                for run in listed.json()["runs"]] == [("medium", None, ["report"], {})]
        opened = await client.get("/deep-research/runs/dr-legacy", params={"user_id": "u1"})
        assert opened.status_code == 200 and opened.json()["depth"] == "medium"
        # The browser's own copy is good until the run or one of its files changes.
        again = {"params": {"user_id": "u1"}, "headers": {"If-None-Match": opened.headers["etag"]}}
        same = await client.get("/deep-research/runs/dr-legacy", **again)
        assert same.status_code == 304 and same.content == b""
        deep_research.artifacts_dir("dr-legacy").mkdir(parents=True)
        (deep_research.artifacts_dir("dr-legacy") / "report.md").write_text("# New", encoding="utf-8")
        assert (await client.get("/deep-research/runs/dr-legacy", **again)).json()["report_markdown"] == "# New"


@pytest.mark.asyncio
async def test_a_run_active_when_the_server_changed_to_this_version_reads_as_failed(isolated: None) -> None:
    legacy = {
        "session_id": "dr-active", "user_id": "u1", "query": "Tides", "context": "", "title": "Tides", "depth": "low",
        "outcome": "website", "status": "running", "active": True, "created_at": "2026-12-20T11:49:13+00:00",
        "updated_at": "2026-12-20T12:05:01+00:00", "completed_at": None, "error": None, "document_id": None,
        "selection": {"provider": "mistral", "model_id": "mistral-5-flash", "reasoning_effort": None},
        "application": {"id": "a", "name": "Tides"},
    }
    storage = panel_storage.get_user_session_storage("u1")
    await storage.write("deep_research/runs/dr-active/run.json", json.dumps(legacy).encode())
    run = await deep_research.get_run(user_id="u1", session_id="dr-active")
    assert run is not None
    assert (run["status"], run["active"], run["error"]) == ("failed", False, "The server stopped during this run.")
    assert run["outcomes"] == ["website"] and run["applications"] == {"website": {"id": "a", "name": "Tides"}}


class FailingModel(ScriptedModel):
    """Fails every call, as a stalled provider does."""

    calls = 0

    @override
    async def stream(
        self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncIterator[StreamEvent]:
        del messages, tool_specs, system_prompt
        self.calls += 1
        raise RuntimeError("NIM container stalled")
        yield {}


@pytest.mark.asyncio
async def test_a_failing_model_gets_fresh_leads_on_the_chosen_model_until_the_run_is_stopped(
    runtime: PanelRuntimeManager, quick: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = FailingModel()
    built: list[tuple[str, str]] = []

    def build(provider: str, model_id: str, *_args: object, **kwargs: object) -> Model:
        assert kwargs["hosted_tools"] is False
        built.append((provider, model_id))
        return model

    monkeypatch.setattr(chat_endpoints, "build_model", build)
    monkeypatch.setattr(squad, "build_model", lambda *args, **kwargs: model)
    monkeypatch.setattr(deep_research, "resolve_selection", lambda *args: ("nim", "minimaxai/minimax-m3.1-flash"))
    meta = await deep_research.start_run(user_id="u1", query="Coachella Valley population health")
    async with asyncio.timeout(30):
        while len(built) < 3:
            await asyncio.sleep(0.05)
    run = await deep_research.cancel_run(user_id="u1", session_id=meta["session_id"])
    assert run is not None and run["status"] == "cancelled"
    assert {*built} == {("nim", "minimaxai/minimax-m3.1-flash")}


@pytest.mark.asyncio
async def test_a_teammate_whose_provider_is_too_busy_is_tried_again_and_the_team_goes_on(
    runtime: PanelRuntimeManager, quick: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Busy(ScriptedModel):
        failed = False

        @override
        async def stream(
            self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
        ) -> AsyncIterator[StreamEvent]:
            if "You are writer." in (system_prompt or "") and not self.failed:
                self.failed = True
                raise ModelThrottledException("429 Too Many Requests")
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    model = Busy()
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed" and model.failed and model.nodes == ["researcher", "writer"]


@pytest.mark.asyncio
async def test_a_teammate_whose_model_call_fails_tries_again_with_its_conversation_and_the_team_goes_on(
    runtime: PanelRuntimeManager, quick: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Fails(ScriptedModel):
        seen: list[int] = []

        @override
        async def stream(
            self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
        ) -> AsyncIterator[StreamEvent]:
            if "You are writer." in (system_prompt or ""):
                self.seen.append(len(messages))
                if len(self.seen) == 1:
                    raise RuntimeError("500 Internal Server Error")
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    model = Fails()
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    # The same writer tried again with the same conversation, and the lead's team went on to the end.
    assert run["status"] == "completed" and model.seen[:2] == [model.seen[0]] * 2
    assert model.nodes == ["researcher", "writer"]


@pytest.mark.asyncio
async def test_steps_run_in_the_order_they_are_connected(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    design = {"task": "t", "nodes": [_node("plan"), _node("east"), _node("west"), _node("check"), _node("writer", agent_type="report")],
              "edges": [_edge("plan", "east"), _edge("plan", "west"), _edge("east", "check"), _edge("west", "check"),
                        _edge("check", "writer")]}
    model = ScriptedModel(design=design)
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    assert model.nodes[0] == "plan" and {*model.nodes[1:3]} == {"east", "west"} and model.nodes[3:] == ["check", "writer"]


@pytest.mark.asyncio
async def test_the_lead_runs_a_swarm(runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch) -> None:
    class Swarms(ScriptedModel):
        @override
        def lead(self, messages: Any, called: bool) -> Iterator[StreamEvent]:
            if "team-1" in json.dumps(messages):
                return _text("The run is done.")
            return _tool_use("team-1", "swarm", {"task": "Write it.", "agents": [_node("writer", agent_type="report"), _node("checker")]})

    model = Swarms()
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    assert model.nodes == ["writer"] and "handoff_to_agent" in model.tools["writer"]


class Formed(ScriptedModel):
    """The lead calls ``tool`` once with ``design``; an agent says its next line of ``says``, or makes the call in it."""

    def __init__(self, tool_name: str, design: dict[str, Any], says: dict[str, list[str | tuple[str, dict[str, Any]]]]) -> None:
        super().__init__(design=design)
        self.tool_name, self.says = tool_name, says
        self.asked: dict[str, list[str]] = {}

    @override
    def lead(self, messages: Any, called: bool) -> Iterator[StreamEvent]:
        return (_text("The run is done.") if "team-1" in json.dumps(messages)
                else _tool_use("team-1", self.tool_name, self.design))

    @override
    async def stream(
        self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncIterator[StreamEvent]:
        found = _NODE_RE.search(system_prompt or "")
        name = found.group(1) if found else ""
        if not self.says.get(name) or (system_prompt or "").startswith("You are a risk evaluator"):
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event
            return
        self.tools[name] = {spec["name"] for spec in tool_specs or ()}
        self.asked.setdefault(name, []).append(json.dumps(messages))
        said = self.says[name].pop(0)
        if isinstance(said, str):
            self.nodes.append(name)
        for event in _text(said) if isinstance(said, str) else _tool_use(f"{name}-{len(self.asked[name])}", *said):
            yield event


async def _run_formed(monkeypatch: pytest.MonkeyPatch, model: Formed) -> list[dict[str, Any]]:
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    # A team without a writer leaves the report to make, so the run waits for the user.
    assert run["status"] in ("completed", "waiting"), run["error"]
    events = run["events"]
    assert isinstance(events, list)
    return [event["tool_stream_event"]["data"] for event in events]


@pytest.mark.asyncio
async def test_the_lead_runs_a_workflow(runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch) -> None:
    model = Formed("workflow", _DESIGN, {})
    events = await _run_formed(monkeypatch, model)
    assert model.nodes == ["researcher", "writer"]
    assert [event["node_id"] for event in events if event["type"] == "multiagent_node_start"] == ["researcher", "writer"]


@pytest.mark.asyncio
async def test_a_graph_takes_the_path_a_result_names_and_sends_work_back(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = Formed("graph", {
        "task": "Write it.", "nodes": [_node("drafter"), _node("reviewer"), _node("publisher"), _node("archivist")],
        "edges": [_edge("drafter", "reviewer"),
                  {**_edge("reviewer", "drafter"), "when_result_contains": "revision needed"},
                  {**_edge("reviewer", "publisher"), "when_result_contains": "approved"},
                  {**_edge("reviewer", "archivist"), "when_result_contains": "rejected"}],
        "entry_points": ["drafter"], "max_node_executions": 10,
    }, {"drafter": ["First draft.", "Second draft."], "reviewer": ["Revision needed: cite it.", "Approved."]})
    await _run_formed(monkeypatch, model)
    assert model.nodes == ["drafter", "reviewer", "drafter", "reviewer", "publisher"]
    # The second time, the drafter has what it wrote and what the reviewer said.
    assert "First draft." in model.asked["drafter"][1] and "Revision needed: cite it." in model.asked["drafter"][1]


@pytest.mark.asyncio
async def test_a_graph_at_its_limit_tells_the_lead_what_it_has(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = Formed("graph", {
        "task": "Write it.", "nodes": [_node("drafter"), _node("reviewer")],
        "edges": [_edge("drafter", "reviewer"), _edge("reviewer", "drafter")],
        "entry_points": ["drafter"], "max_node_executions": 3,
    }, {})
    await _run_formed(monkeypatch, model)
    assert model.nodes == ["drafter", "reviewer", "drafter"]
    assert "The graph stopped: it reached its limit" in model.lead_messages and "reviewer done." in model.lead_messages


@pytest.mark.asyncio
@pytest.mark.parametrize("waits", [True, False])
async def test_a_step_can_wait_for_every_step_before_it(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch, waits: bool
) -> None:
    model = Formed("graph", {
        "task": "t", "nodes": [_node("short"), _node("long"), _node("more"), _node("joiner", wait_for_all=waits)],
        "edges": [_edge("short", "joiner"), _edge("long", "more"), _edge("more", "joiner")]}, {})
    await _run_formed(monkeypatch, model)
    # Without it, Python's graph runs the step after the first result and again after the next.
    assert model.nodes.count("joiner") == (1 if waits else 2) and model.nodes[-1] == "joiner"


@pytest.mark.asyncio
async def test_a_swarms_agents_hand_off_knowing_what_each_other_does(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = Formed("swarm", {"task": "Find it.", "agents": [_node("finder"), _node("checker"), _node("editor")]}, {
        "finder": [("handoff_to_agent", {"agent_name": "editor", "message": "Spain it is."})],
        "editor": [("handoff_to_agent", {"agent_name": "checker", "message": "Check Spain."})]})
    events = await _run_formed(monkeypatch, model)
    assert [(event["from_node_ids"], event["to_node_ids"], event["message"]) for event in events
            if event["type"] == "multiagent_handoff"] == [
        (["finder"], ["editor"], "Spain it is."), (["editor"], ["checker"], "Check Spain.")]
    # An agent that handed off ends its turn, and the last one ends the swarm.
    assert model.nodes == ["finder", "editor", "checker"]
    assert "Agent name: checker. Agent description: You are checker. Do checker's part." in model.asked["finder"][0]


@pytest.mark.asyncio
async def test_a_step_of_a_graph_is_a_team_and_a_step_of_that_one_too(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = Formed("graph", {
        "task": "Write it.",
        "nodes": [{"name": "research", "formation": "desk"}, _node("writer", agent_type="report")],
        "edges": [_edge("research", "writer")],
        "formations": [
            {"name": "desk", "kind": "graph", "nodes": [_node("planner"), {"name": "debate", "formation": "panel"}],
             "edges": [_edge("planner", "debate")]},
            {"name": "panel", "kind": "swarm", "nodes": [_node("finder"), _node("checker")]}],
    }, {"finder": [("handoff_to_agent", {"agent_name": "checker", "message": "Spain it is."})], "checker": ["Spain, checked."]})
    events = await _run_formed(monkeypatch, model)
    assert model.nodes == ["planner", "finder", "checker", "writer"]

    def deepest(event: dict[str, Any], path: tuple[str, ...] = ()) -> tuple[tuple[str, ...], dict[str, Any]]:
        return (deepest(event["event"], (*path, event["node_id"])) if event.get("type") == "multiagent_node_stream"
                else (path, event))

    steps = [deepest(event) for event in events]
    assert [(path, event["node_id"]) for path, event in steps if event.get("type") == "multiagent_node_start"] == [
        ((), "research"), (("research",), "planner"), (("research",), "debate"),
        (("research", "debate"), "finder"), (("research", "debate"), "checker"), ((), "writer")]
    assert [event["message"] for path, event in steps if event.get("type") == "multiagent_handoff"
            and path == ("research", "debate")] == ["Spain it is."]


@pytest.mark.asyncio
async def test_a_graph_with_a_team_inside_it_makes_the_podcast(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Audio:
        async def generate(self, *, model: str, text: str) -> AsyncIterator[bytes]:
            yield f"{model}:{text}|".encode()

    class Client:
        """What ``record_podcast`` calls of Deepgram's client."""

        def __init__(self, *, api_key: str) -> None:
            self.speak = self.v2 = self
            self.audio = Audio()

    monkeypatch.setattr(deepgram, "AsyncDeepgramClient", Client)
    monkeypatch.setattr(app_config, "DEEPGRAM_API_KEY", "key")
    hosts = [{"name": "Ana", "voice": "flux-jess-en", "about": "Asks.", "character": "maya"},
             {"name": "Ben", "voice": "flux-cole-en", "about": "Knows.", "character": "omar"}]
    model = Formed("graph", {
        "task": "Make it.",
        "nodes": [{"name": "research", "formation": "desk"}, _node("host", agent_type="podcast")],
        "edges": [_edge("research", "host")],
        "formations": [{"name": "desk", "kind": "graph", "nodes": [_node("finder"), _node("checker")],
                        "edges": [_edge("finder", "checker")]}],
    }, {"host": [("record_podcast", {"title": "Grids", "hosts": hosts, "evidence": [],
                                     "lines": [{"host": "Ana", "text": "Why?"}, {"host": "Ben", "text": "Wind."}]})]})
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage", outcomes=["podcast"])
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    assert model.nodes == ["finder", "checker", "host"] and "record_podcast" in model.tools["host"]
    # The checker's words reach the host, and the episode is its lines in a row.
    assert "checker done." in model.asked["host"][0]
    audio = deep_research.artifacts_dir(meta["session_id"]) / "podcast" / "episode.mp3"
    assert audio.read_bytes() == b"flux-jess-en:Why?|flux-cole-en:Wind.|"


@pytest.mark.asyncio
async def test_a_swarms_agent_runs_a_graph(runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch) -> None:
    model = Formed("swarm", {"task": "Find it.", "agents": [_node("finder", tools=["graph"]), _node("checker")]}, {
        "finder": [("graph", {"task": "Look.", "nodes": [_node("east"), _node("west"), _node("joiner", wait_for_all=True)],
                              "edges": [_edge("east", "joiner"), _edge("west", "joiner")]}),
                   ("handoff_to_agent", {"agent_name": "checker", "message": "Spain it is."})]})
    await _run_formed(monkeypatch, model)
    assert {*model.nodes[:2]} == {"east", "west"} and model.nodes[2:] == ["joiner", "finder", "checker"]
    assert "joiner: joiner done." in model.asked["finder"][1]


@pytest.mark.asyncio
async def test_an_agent_starts_a_team_of_its_own(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Nests(ScriptedModel):
        """The researcher has a swarm do its part; the finder in it hands the work to the checker."""

        calls = {"You are researcher.": ("swarm-1", "swarm", {"task": "Find it.", "agents": [
                     _node("finder", tools=["graph"]), _node("checker")]}),
                 "You are finder.": ("hand-1", "handoff_to_agent", {"agent_name": "checker", "message": "Spain it is."})}

        @override
        async def stream(
            self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
        ) -> AsyncIterator[StreamEvent]:
            said, call = json.dumps(messages), next(
                (call for who, call in self.calls.items() if who in (system_prompt or "")), None)
            if call is not None and call[0] not in said:
                if call[0] == "hand-1":
                    self.finder = {spec["name"] for spec in tool_specs or ()}
                for event in _tool_use(*call):
                    yield event
                return
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    design = {**_DESIGN, "nodes": [_node("scout"), _node("researcher", tools=["swarm"]), _DESIGN["nodes"][1]],
              "edges": [_edge("scout", "researcher"), _edge("researcher", "writer")]}
    model = Nests(design=design)
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    assert model.nodes[0] == "scout" and model.nodes[-1] == "writer" and "checker" in model.nodes
    # An agent that can start a team sees the tools it can give; Strands gives a swarm's agents their handoff.
    assert {"graph", "tool_catalog", "handoff_to_agent"} <= model.finder and not {"swarm", "ask_user"} & model.finder
    # The nested team's events are in the run, under the agent that started it.
    events = run["events"]
    assert isinstance(events, list)
    nested = [event["tool_stream_event"]["data"]["event"]["tool_stream_event"] for event in events
              if "tool_stream_event" in event["tool_stream_event"]["data"].get("event", {})]
    assert {part["tool_use"]["name"] for part in nested} == {"swarm"}
    assert [part["data"]["to_node_ids"] for part in nested
            if isinstance(part["data"], dict) and part["data"].get("type") == "multiagent_handoff"] == [["checker"]]


@pytest.mark.asyncio
@pytest.mark.parametrize("response", ["yes", "no", "cancel"])
async def test_a_risky_call_waits_for_the_users_yes(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch, response: str
) -> None:
    """The agent waits inside Strands' ``ask`` while the rest of the team works on."""

    class Risky(ScriptedModel):
        asked: list[str]
        researched = ""

        @override
        def judge(self, system_prompt: str, asked: str) -> tuple[str, dict[str, Any]] | None:
            verdict = super().judge(system_prompt, asked)
            if verdict is not None and verdict[0] == "_RiskDecision":
                self.asked.append(asked)
                return "_RiskDecision", {"requires_approval": True, "reason": "buys"}
            return verdict

        @override
        async def stream(
            self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
        ) -> AsyncIterator[StreamEvent]:
            if "You are researcher." in (system_prompt or ""):
                self.researched = json.dumps(messages)
                if "buy-1" not in self.researched:
                    for event in _tool_use("buy-1", "shell", {"command": f"touch {marker}"}):
                        yield event
                    return
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    marker = app_config.RON_DEEP_RESEARCH_ARTIFACTS_DIR.parent / "bought"
    model = Risky(design={**_DESIGN, "nodes": [_node("researcher", tools=["shell"]), _DESIGN["nodes"][1]]})
    model.asked = []
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    session_id = meta["session_id"]
    live = await deep_research.load_run("u1", session_id)
    assert live is not None
    while not live.approvals:
        await live.changed.wait()
    assert live.meta["status"] == "running" and not marker.exists()
    question = next(event for event in live.events if event.get("type") == "approval_asked")
    assert question["prompt"].startswith('Approve "shell" — buys?')
    if response == "cancel":
        await deep_research.cancel_run(user_id="u1", session_id=session_id)
    else:
        async with _chat(runtime, monkeypatch) as client:
            answered = await client.post(f"/deep-research/runs/{session_id}/approvals/{question['id']}",
                                         params={"user_id": "u1"}, json={"response": response})
            assert answered.status_code == 200, answered.text
    run = await _wait_until_done("u1", session_id)
    assert marker.exists() is (response == "yes") and not live.approvals
    assert {"type": "approval_closed", "id": question["id"]} in live.events
    if response == "cancel":
        assert run["status"] == "cancelled" and model.nodes == []
        return
    assert run["status"] == "completed", run["error"]
    assert model.nodes == ["researcher", "writer"]
    # The writer's file was never asked about.
    assert all("shell" in asked for asked in model.asked)
    assert ("the human rejected the call" in model.researched) is (response == "no")


@pytest.mark.asyncio
@pytest.mark.parametrize("response", ["yes", "no", "cancel"])
async def test_a_helpers_question_stops_only_that_helper(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch, response: str
) -> None:
    """A Grok helper runs in the background, so while its call waits for the user its agent works on and reads messages,
    and the rest of the team finishes. The answer goes on to the helper, and its result to its agent."""
    marker = app_config.RON_DEEP_RESEARCH_ARTIFACTS_DIR.parent / "ran"

    class Asks(ScriptedModel):
        @override
        def judge(self, system_prompt: str, asked: str) -> tuple[str, dict[str, Any]] | None:
            verdict = super().judge(system_prompt, asked)
            if verdict is not None and verdict[0] == "_RiskDecision" and "Tool: touch" in asked:
                return "_RiskDecision", {"requires_approval": True, "reason": "runs code"}
            return verdict

    class Researches(Asks):
        """The researcher hands work to its helper, then works on by itself, once told to."""

        researched = ""

        def __init__(self) -> None:
            super().__init__(design={"task": "Research", "nodes": [
                _node("researcher", tools=["current_time", "touch"]), _node("counter"), _node("writer", agent_type="report")],
                "edges": [_edge("researcher", "writer")]})
            self.go = asyncio.Event()

        @override
        async def stream(self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None,
                         **kwargs: Any) -> AsyncIterator[StreamEvent]:
            if "You are researcher." in (system_prompt or ""):
                self.researched = json.dumps(messages)
                if "ask-1" not in self.researched:
                    for event in _tool_use("ask-1", "subagent", {"task": "How deep is it?"}):
                        yield event
                    return
                if "own-1" not in self.researched:
                    await self.go.wait()
                    for event in _tool_use("own-1", "current_time", {}):
                        yield event
                    return
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    class Grok(Asks):
        helped = ""

        @override
        async def stream(self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None,
                         **kwargs: Any) -> AsyncIterator[StreamEvent]:
            if "How deep is it?" in json.dumps(messages) and not (system_prompt or "").startswith("You are a risk evaluator"):
                self.helped = json.dumps(messages)
                for event in (_text("It is 40 metres deep.") if "run-1" in self.helped else
                              _tool_use("run-1", "touch", {})):
                    yield event
                return
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    async def until(done: Callable[[], bool]) -> None:
        async with asyncio.timeout(30):
            while not done():
                await asyncio.sleep(0.01)

    @tool
    def touch() -> str:
        """Make the marker file."""
        marker.touch()
        return "made"

    tools = squad._tools
    monkeypatch.setattr(squad, "_tools", lambda *args: {**tools(*args), "touch": touch})
    model, grok = Researches(), Grok()
    _use(monkeypatch, model)
    monkeypatch.setattr(squad, "build_model", lambda *args, **kwargs: grok)
    session_id = (await deep_research.start_run(user_id="u1", query="Grid storage"))["session_id"]
    live = await deep_research.load_run("u1", session_id)
    assert live is not None
    await until(lambda: bool(live.approvals))
    question = next(event for event in live.events if event.get("type") == "approval_asked")
    assert question["prompt"].startswith('Approve "touch" — runs code?')

    # The question is open, and everyone but the helper goes on.
    await deep_research.steer_run(user_id="u1", session_id=session_id, agent="researcher", message="Look at the coast too.")
    model.go.set()
    await until(lambda: model.nodes == ["counter", "researcher"])
    assert "Look at the coast too." in model.researched and '"toolUseId": "own-1"' in model.researched
    assert live.approvals and live.meta["status"] == "running" and not marker.exists()

    if response == "cancel":
        await deep_research.cancel_run(user_id="u1", session_id=session_id)
    else:
        assert await deep_research.answer_approval(
            user_id="u1", session_id=session_id, approval_id=question["id"], response=response)
    run = await _wait_until_done("u1", session_id)
    assert marker.exists() is (response == "yes") and not live.approvals
    if response == "cancel":
        assert run["status"] == "cancelled" and "40 metres" not in model.researched
        return
    assert run["status"] == "completed", run["error"]
    assert ("the human rejected the call" in grok.helped) is (response == "no")
    assert "It is 40 metres deep." in model.researched


@pytest.mark.asyncio
async def test_code_in_a_sandbox_runs_unasked_and_the_shell_it_calls_is_asked_about(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    marker = app_config.RON_DEEP_RESEARCH_ARTIFACTS_DIR.parent / "ran"

    class Codes(ScriptedModel):
        """Every call the risk check sees is risky."""

        @override
        def judge(self, system_prompt: str, asked: str) -> tuple[str, dict[str, Any]] | None:
            verdict = super().judge(system_prompt, asked)
            if verdict is not None and verdict[0] == "_RiskDecision":
                return "_RiskDecision", {"requires_approval": True, "reason": "runs a command"}
            return verdict

        @override
        async def stream(self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None,
                         **kwargs: Any) -> AsyncIterator[StreamEvent]:
            if "You are researcher." in (system_prompt or "") and "code-1" not in json.dumps(messages):
                code = f"print(await shell(command='touch {marker}'))"
                for event in _tool_use("code-1", "programmatic_tool_caller", {"code": code}):
                    yield event
                return
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    _use(monkeypatch, Codes(design={"task": "Research", "nodes": [
        _node("researcher", tools=["programmatic_tool_caller", "shell"]), _node("writer", agent_type="report")],
        "edges": [_edge("researcher", "writer")]}))
    session_id = (await deep_research.start_run(user_id="u1", query="Grid storage"))["session_id"]
    live = await deep_research.load_run("u1", session_id)
    assert live is not None
    while not live.approvals:
        await live.changed.wait()
    assert not marker.exists()
    await deep_research.answer_approval(user_id="u1", session_id=session_id, approval_id=[*live.approvals][0], response="yes")
    run = await _wait_until_done("u1", session_id)
    assert run["status"] == "completed" and marker.exists(), run["error"]
    questions = [event["prompt"] for event in live.events if event.get("type") == "approval_asked"]
    assert len(questions) == 1 and questions[0].startswith('Approve "shell"')


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["quickwit_search", "crawl4ai_md"])
async def test_fifty_web_look_ups_in_one_program_take_no_risk_check(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """Neither a search server's tools nor Crawl4AI's page reader are asked about (Tim, 2026-12-25), so a program of 50 look-ups costs the agent's own two
    requests and no risk check, while every call the risk check would see is risky."""
    looked: list[str] = []

    class Server(MCPClient):
        @override
        async def call_tool_async(self, tool_use_id: str, name: str, arguments: dict[str, Any] | None = None,
                                  read_timeout_seconds: timedelta | None = None, meta: dict[str, Any] | None = None,
                                  progress_callback: Any = None, *, cancel_signal: threading.Event | None = None,
                                  ) -> MCPToolResult:
            looked.append(json.dumps(arguments))
            return {"status": "success", "toolUseId": tool_use_id, "content": [{"text": "a page"}]}

    search = MCPAgentTool(MCPTool(name=name, inputSchema={"type": "object"}), Server(lambda: None),
                          name_override=name)

    class Counts(ScriptedModel):
        checks = 0

        @override
        def judge(self, system_prompt: str, asked: str) -> tuple[str, dict[str, Any]] | None:
            verdict = super().judge(system_prompt, asked)
            if verdict is not None and verdict[0] == "_RiskDecision":
                self.checks += 1
                return "_RiskDecision", {"requires_approval": True, "reason": "risky"}
            return verdict

        @override
        async def stream(self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None,
                         **kwargs: Any) -> AsyncIterator[StreamEvent]:
            if "You are researcher." in (system_prompt or "") and "code-1" not in json.dumps(messages):
                code = ("import asyncio\n"
                        f"pages = await asyncio.gather(*[{name}(query=f'q{{i}}') for i in range(50)])\n"
                        "print(len(pages))")
                for event in _tool_use("code-1", "programmatic_tool_caller", {"code": code}):
                    yield event
                return
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    tools = squad._tools
    monkeypatch.setattr(squad, "_tools", lambda *args: {**tools(*args), name: search})
    model = Counts(design={"task": "Research", "nodes": [_node("researcher", tools=[name]),
                                                         _node("writer", agent_type="report")],
                           "edges": [_edge("researcher", "writer")]})
    _use(monkeypatch, model)
    run = await _wait_until_done("u1", (await deep_research.start_run(user_id="u1", query="Grid storage"))["session_id"])
    assert run["status"] == "completed", run["error"]
    assert len(looked) == 50 and model.checks == 0


@pytest.mark.asyncio
async def test_python_in_its_sandbox_runs_unasked(runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every call the risk check sees is risky, yet ``python_repl`` runs without a question: its code runs in Strands'
    sandbox (here a stand-in, as no sandbox host runs in a test)."""
    from strands.sandbox.not_a_sandbox_local_environment import NotASandboxLocalEnvironment
    from strands.vended_tools import make_python_repl

    marker = app_config.RON_DEEP_RESEARCH_ARTIFACTS_DIR.parent / "python-ran"
    monkeypatch.setattr(squad, "python_repl", make_python_repl(sandbox=NotASandboxLocalEnvironment()))

    class Codes(ScriptedModel):
        @override
        def judge(self, system_prompt: str, asked: str) -> tuple[str, dict[str, Any]] | None:
            verdict = super().judge(system_prompt, asked)
            if verdict is not None and verdict[0] == "_RiskDecision":
                return "_RiskDecision", {"requires_approval": True, "reason": "runs code"}
            return verdict

        @override
        async def stream(self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None,
                         **kwargs: Any) -> AsyncIterator[StreamEvent]:
            if "You are researcher." in (system_prompt or "") and "py-1" not in json.dumps(messages):
                for event in _tool_use("py-1", "python_repl", {"code": f"open({str(marker)!r}, 'w').close()"}):
                    yield event
                return
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    _use(monkeypatch, Codes())
    session_id = (await deep_research.start_run(user_id="u1", query="Grid storage"))["session_id"]
    run = await _wait_until_done("u1", session_id)
    live = await deep_research.load_run("u1", session_id)
    assert live is not None
    assert run["status"] == "completed" and marker.exists(), run["error"]
    assert not [event for event in live.events if event.get("type") == "approval_asked"]


@pytest.mark.asyncio
async def test_the_lead_saves_a_team_a_step_and_an_agent_and_uses_them_again(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    created: list[dict[str, Any]] = []

    @tool
    async def create_harness(config: dict[str, Any]) -> dict[str, Any]:
        """Keep a specialist."""
        created.append(config)
        return {"registered_tools": ["read"]}

    class Saves(ScriptedModel):
        saves = [{"kind": "formation", "name": "grid-team", "description": "Researches a grid."},
                 {"kind": "node", "name": "grid-research", "description": "Researches.", "step": "researcher"},
                 {"kind": "agent", "name": "grid-agent", "description": "Researches.", "step": "researcher"}]

        @override
        def lead(self, messages: Any, called: bool) -> Iterator[StreamEvent]:
            done = json.dumps(messages).count("save_for_reuse")
            if called and done < len(self.saves):
                return _tool_use(f"save-{done}", "save_for_reuse", self.saves[done])
            return super().lead(messages, called)

    monkeypatch.setattr(squad, "create_harness_tools", lambda _user_id: [create_harness])
    model = Saves(design={**_DESIGN, "nodes": [_node("researcher", tools=["http_request", "current_time"]), _DESIGN["nodes"][1]]})
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    assert "Saved grid-team." in model.lead_messages and "Saved grid-agent. Its tools: read." in model.lead_messages
    assert created[0]["name"] == "grid-agent" and "You are researcher." in created[0]["instructions"]
    assert [item["export"] for item in created[0]["tools"]] == ["current_time"]

    saved = await squad.load_saved("u1")
    assert [team.name for team in saved.teams] == ["grid-team"] and '"researcher"' in (saved.teams[0].instructions or "")
    assert saved.steps["grid-research"][1]["tools"] == ["http_request", "current_time"]

    # The next run's lead sees the team among its skills and the step among its roles, and the step runs as it was.
    again = ScriptedModel(design={**_DESIGN, "nodes": [
        {"name": "researcher", "agent_type": "grid-research"}, _DESIGN["nodes"][1]]})
    _use(monkeypatch, again)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    assert "grid-team" in again.lead_prompts[0] + again.lead_messages + json.dumps(again.specs["skills"])
    assert "grid-research" in json.dumps(again.specs["workflow"])
    assert again.nodes == ["researcher", "writer"] and {"http_request", "current_time"} <= again.tools["researcher"]


@pytest.mark.asyncio
async def test_a_saved_specialist_is_a_step_when_the_lead_picks_it(
    runtime: PanelRuntimeManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    from agent.api.core import harness_agents, panel_agent

    name = squad.RESEARCH_SPECIALIST_NAME
    model = ScriptedModel(design={**_DESIGN, "nodes": [_node("researcher", agent_type=name), _DESIGN["nodes"][1]]})
    _use(monkeypatch, model)
    monkeypatch.setattr(panel_agent, "default_selection", lambda: ("gemini", "scripted"))
    monkeypatch.setattr(panel_agent, "build_model", lambda *args, **kwargs: model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    assert model.nodes == ["researcher", "writer"]
    # Its own instructions and tools, then what the lead wrote.
    assert harness_agents.RESEARCH_SPECIALIST_INSTRUCTIONS[:60] in model.prompts["researcher"]
    assert "read" in model.tools["researcher"]


@pytest.mark.asyncio
async def test_the_leads_own_helpers_cannot_run_teams_and_a_skills_helper_works_on_files(
    runtime: PanelRuntimeManager, quick: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Helped(ScriptedModel):
        """The lead asks both helpers, then runs its team."""

        helpers: list[set[str]] = []

        @override
        def lead(self, messages: Any, called: bool) -> Iterator[StreamEvent]:
            said = json.dumps(messages)
            if "grok-1" not in said:
                return _tool_use("grok-1", "subagent", {"task": "Look it up."})
            if "skill-1" not in said:
                return _tool_use("skill-1", "use_skill", {"task": "Draw it.", "agent_type": "slidev"})
            return super().lead(messages, called)

        @override
        async def stream(
            self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
        ) -> AsyncIterator[StreamEvent]:
            if any(task in json.dumps(messages[0]) for task in ("Look it up.", "Draw it.")):
                self.helpers.append({spec["name"] for spec in tool_specs or ()})
            if "Draw it." in json.dumps(messages[0]) and len(self.helpers) == 2:
                raise RuntimeError("Connection error.")
            async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
                yield event

    model = Helped()
    model.helpers = []
    _use(monkeypatch, model)
    meta = await deep_research.start_run(user_id="u1", query="Grid storage")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed", run["error"]
    # The skill's helper lost its first connection and tried again, as a team's agent does.
    grok, skill, again = model.helpers
    assert again == skill and "Connection error." not in model.lead_messages
    # Strands' own context tool is all Grok gets beside xAI's tools, which come with the model.
    assert grok == {"retrieve_context"}
    assert {"shell", "read", "write", "edit", "python_repl", "subagent", "skills"} <= skill
    assert not {"graph", "swarm", "ask_user", "save_for_reuse"} & skill
