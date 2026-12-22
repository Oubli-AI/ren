"""Offline tests for Squad: the lead as the harness builds it, the graphs it runs, the kept events and the runs.

The lead and the agents its graph starts run on ``ScriptedModel``, a Strands ``Model`` that calls Strands' vended
``graph`` tool where a real lead would, so nothing leaves the machine.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Iterator
import io
import json
import math
from pathlib import Path
import re
from typing import Any, override

from fastapi import FastAPI
import httpx
from PIL import Image
import pytest
from strands import Agent, tool
from strands.models.model import Model
from strands.multiagent import Status
from strands.multiagent.base import MultiAgentResult, NodeResult
from strands.session import SnapshotSessionManager
from strands.storage import InMemoryStorage
from strands.tools import ToolProvider
from strands.types.exceptions import EventLoopException, StorageError
from strands.types.streaming import StreamEvent
from strands.types.tools import AgentTool
from strands.vended_plugins.todos import Todos

from agent.api.core import config as app_config
from agent.api.core import deep_research, panel_storage
from agent.api.core.deep_research_tools import deep_research_tools
from agent.api.core.failure_note import describe
from agent.api.core.user_steering import Steer, UserSteering
from agent.api.endpoints import deep_research as deep_research_endpoints

#: The two agents the scripted lead's graph starts, the first running before the second.
_NODES: list[dict[str, str]] = [
    {"name": "researcher", "instructions": "You are researcher. Research the question."},
    {"name": "writer", "instructions": "You are writer. Write what the researcher found."},
]
#: What Strands' own context manager (``context_manager="auto"``) adds to an agent.
CONTEXT_TOOLS = {"retrieve_context"}
_NODE_RE = re.compile(r"^You are (\w+)\.", re.MULTILINE)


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
    """The lead (the agent with the ``graph`` tool) runs one graph of ``_NODES``, then answers; each node answers."""

    def __init__(self, gate: asyncio.Event | None = None) -> None:
        self.gate = gate
        self.nodes: list[str] = []
        self.lead_prompts: list[str] = []

    def update_config(self, **model_config: Any) -> None:
        del model_config

    def get_config(self) -> dict[str, Any]:
        return {"model_id": "scripted"}

    async def structured_output(
        self, output_model: Any, prompt: Any, system_prompt: Any = None, **kwargs: Any
    ) -> AsyncGenerator[dict[str, Any], None]:
        raise NotImplementedError
        yield {}

    async def stream(
        self,
        messages: Any,
        tool_specs: list[Any] | None = None,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamEvent]:
        if self.gate is not None:
            await self.gate.wait()
        names = {spec["name"] for spec in tool_specs or ()}
        called = any(
            "toolUse" in block
            for message in messages
            if message.get("role") == "assistant"
            for block in message.get("content") or ()
        )
        node = _NODE_RE.search(system_prompt or "")
        if "graph" in names:
            self.lead_prompts.append(system_prompt or "")
            events = _text("The run is done.") if called else _tool_use(
                "graph-1", "graph", {"task": "Research and write.", "nodes": _NODES,
                                     "edges": [{"from_node": "researcher", "to_node": "writer"}]}
            )
        else:
            self.nodes.append(node.group(1) if node else "")
            events = _text(f"{node.group(1) if node else 'agent'} done.")
        for event in events:
            yield event


@pytest.fixture
def isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(panel_storage, "_storage", InMemoryStorage())
    monkeypatch.setattr(app_config, "RON_DEEP_RESEARCH_ARTIFACTS_DIR", tmp_path / "artifacts")
    monkeypatch.setattr(app_config, "RON_DEEP_RESEARCH_ENABLED", True)
    monkeypatch.setattr(deep_research, "_RUNS", {})


@pytest.fixture
def scripted(monkeypatch: pytest.MonkeyPatch) -> ScriptedModel:
    model = ScriptedModel()
    monkeypatch.setattr(deep_research, "build_model", lambda *args, **kwargs: model)
    monkeypatch.setattr(deep_research, "resolve_selection", lambda *args: ("gemini", "scripted"))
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
    monkeypatch.setattr(deep_research, "computer_client", ComputerTools)


def _lead(outcome: deep_research.Outcome = "report", session_id: str = "dr-lead") -> Agent:
    return deep_research.build_squad_agent(
        session_id=session_id, user_id="u1", model=deep_research.build_research_model("gemini", "scripted"),
        depth="high", outcome=outcome,
    )


def test_build_outcomes_are_offered_only_with_the_workspace_computer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_config, "COMPUTER_MCP_URL", "")
    assert deep_research.available_outcomes() == ("report", "deck", "datagrid")
    assert asyncio.run(deep_research_endpoints.get_deep_research_status())["outcomes"] == ["report", "deck", "datagrid"]
    monkeypatch.setattr(app_config, "COMPUTER_MCP_URL", "http://computer:8080/computer/mcp")
    monkeypatch.setattr(app_config, "COMPUTER_MCP_TOKEN", "token")
    assert deep_research.available_outcomes() == deep_research.VALID_OUTCOMES
    status = asyncio.run(deep_research_endpoints.get_deep_research_status())
    assert status["outcomes"] == list(deep_research.VALID_OUTCOMES)
    # The tool Oubli's agents start a run with names every outcome a run can make.
    start = deep_research_tools(user_id="u1")[0]
    assert tuple(start.tool_spec["inputSchema"]["json"]["properties"]["outcome"]["enum"]) == deep_research.VALID_OUTCOMES


def test_the_lead_holds_strands_graph_and_swarm_tools_and_the_documented_options(
    isolated: None, scripted: ScriptedModel
) -> None:
    lead = _lead()
    names = set(lead.tool_names)
    # Strands draws an agent's tools from the lead's own (``strands.multiagent.spec``), so the lead holds them all.
    assert {"graph", "swarm", "subagent", "use_skill", "skills", "todo_write", "shell", "read", "write", "edit",
            "programmatic_tool_caller", "render_workflow", "http_request"} <= names
    assert not {"load_tool", "computer_start_process", "register_application", "handoff_to_agent"} & names
    assert deep_research.SQUAD_LEAD_ROLE in (lead.system_prompt or "")
    assert isinstance(lead._session_manager, SnapshotSessionManager)
    assert any(isinstance(plugin, Todos) for plugin in lead._plugin_registry._plugins.values())
    prompt = lead.system_prompt or ""
    assert deep_research.OUTCOME_FILES["report"] in prompt
    assert "research depth high" in prompt and str(deep_research.artifacts_dir("dr-lead").resolve()) in prompt
    graph_spec = next(spec for spec in lead.tool_registry.get_all_tool_specs() if spec["name"] == "graph")
    # The run page draws each graph and swarm from its stream, so neither is offered the background.
    assert "_background_execution" not in graph_spec["inputSchema"]["json"]["properties"]
    assignable = graph_spec["inputSchema"]["json"]["properties"]["nodes"]["items"]["properties"]["tools"]["items"]["enum"]
    assert {"render_workflow", "http_request", "shell", "read", "write", "edit", "programmatic_tool_caller",
            "subagent", "use_skill", "skills", "todo_write", "swarm"} == set(assignable)
    # Everything the lead can assign is a tool it owns, which is all the default builder can give.
    assert set(assignable) <= names


class NestingModel(ScriptedModel):
    """The lead's graph has an agent that opens a skill, then runs a swarm, whose agent answers."""

    def __init__(self) -> None:
        super().__init__()
        self.tools: dict[str, set[str]] = {}
        self.results: dict[str, str] = {}

    @override
    async def stream(
        self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncIterator[StreamEvent]:
        match = _NODE_RE.search(system_prompt or "")
        name = match.group(1) if match else "lead"
        self.tools[name] = {spec["name"] for spec in tool_specs or ()}
        self.results[name] = json.dumps(messages)
        turn = sum(message["role"] == "assistant" for message in messages)
        calls: dict[str, list[tuple[str, dict[str, Any]]]] = {
            "lead": [("graph", {"task": "Research.", "edges": [], "nodes": [
                {"name": "team", "instructions": "You are team.", "tools": ["skills", "swarm", "graph", "read"]},
                {"name": "solo", "instructions": "You are solo."},
            ]})],
            "team": [("skills", {"skill_name": "research"}), ("swarm", {"task": "Check it.", "agents": [
                {"name": "checker", "instructions": "You are checker.", "tools": ["read", "graph", "shell"]},
            ]})],
        }
        mine = calls.get(name, [])
        for event in _tool_use(f"{name}-{turn}", *mine[turn]) if turn < len(mine) else _text(f"{name} done."):
            yield event


def test_the_graph_builds_its_agents_from_the_leads_tools_and_nests_a_swarm(
    isolated: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = NestingModel()
    monkeypatch.setattr(deep_research, "build_model", lambda *args, **kwargs: model)
    steering = UserSteering()
    lead = deep_research.build_squad_agent(
        session_id="dr-nest", user_id="u1", model=model, depth="high", steering=steering)
    steering.root = lead
    steering.send(Steer("s1", "checker", "Check the dates."))
    result = lead("Research it.")
    assert "lead done." in str(result)
    # Each agent has the tools it was given, less its own kind: a graph's agent never gets ``graph``.
    assert model.tools["team"] == {"skills", "swarm", "read"} | (model.tools["team"] & CONTEXT_TOOLS)
    # An agent given no tools list has every tool the lead can assign, so it can hand its work on.
    assert {"subagent", "use_skill", "skills", "swarm", "shell", "http_request"} <= model.tools["solo"]
    assert "graph" not in model.tools["solo"]
    # The swarm's agent only gets what the agent that started it owns.
    assert "read" in model.tools["checker"] and not {"graph", "swarm", "shell"} & model.tools["checker"]
    # The skill opened, and the user's message reached the nested agent.
    assert "not found" not in model.results["team"] and "team-0" in model.results["team"]
    assert "Check the dates." in model.results["checker"]


@pytest.mark.parametrize("outcome", sorted(deep_research.BUILD_OUTCOMES))
def test_a_build_outcome_has_opencode_build_it(
    isolated: None, scripted: ScriptedModel, computer: None, outcome: deep_research.Outcome
) -> None:
    lead = _lead(outcome)
    prompt = lead.system_prompt or ""
    assert deep_research.BUILD_NOTES[outcome] in prompt
    assert "REN_USER_ID=u1 opencode run" in prompt and "--continue" in prompt and "report.md" not in prompt
    graph_spec = next(spec for spec in lead.tool_registry.get_all_tool_specs() if spec["name"] == "graph")
    assert "register_application" in graph_spec["inputSchema"]["json"]["properties"]["nodes"]["items"]["properties"][
        "tools"]["items"]["enum"]


def test_the_web_tools_are_the_documented_mcp_servers(monkeypatch: pytest.MonkeyPatch) -> None:
    from agent.api.core import web_tools

    for name in ("EXA_API_KEY", "BRIGHTDATA_API_KEY", "QUICKWIT_URL"):
        monkeypatch.setattr(app_config, name, "")
    assert web_tools.hosted_web_mcp_servers() == {}
    monkeypatch.setattr(app_config, "EXA_API_KEY", "ex")
    monkeypatch.setattr(app_config, "BRIGHTDATA_API_KEY", "bd")
    monkeypatch.setattr(app_config, "QUICKWIT_URL", "http://quickwit:7280")
    assert web_tools.hosted_web_mcp_servers() == {
        "exa": {"url": "https://mcp.exa.ai/mcp", "headers": {"x-api-key": "ex"}},
        "brightdata": {"url": "https://mcp.brightdata.com/mcp?token=bd"},
        "quickwit": {"url": "http://quickwit:7280/mcp"},
    }


@pytest.mark.asyncio
async def test_a_build_outcome_needs_the_computer_a_mobile_app_an_account_and_the_run_keeps_its_app(
    isolated: None, scripted: ScriptedModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(app_config, "COMPUTER_MCP_URL", "")
    with pytest.raises(ValueError, match="workspace computer"):
        await deep_research.start_run(user_id="u1", query="A tide-table app", outcome="mobile_app")
    monkeypatch.setattr(app_config, "COMPUTER_MCP_URL", "http://computer:8080/computer/mcp")
    monkeypatch.setattr(app_config, "COMPUTER_MCP_TOKEN", "token")
    with pytest.raises(ValueError, match="Sign in to Oubli"):
        await deep_research.start_run(user_id="u1", query="A tide-table app", outcome="mobile_app")
    monkeypatch.setattr(deep_research, "computer_client", ComputerTools)
    listeners: list[Callable[[deep_research.Application], None]] = []
    build = deep_research.build_squad_agent

    def capture(**kwargs: Any) -> Agent:
        listeners.append(kwargs["on_application"])
        return build(**kwargs)

    async def hold(run: Any, lead: Agent, task: str, respawn: Any, note: Any) -> None:
        del run, lead, task, respawn, note

    monkeypatch.setattr(deep_research, "build_squad_agent", capture)
    monkeypatch.setattr(deep_research, "_execute", hold)
    meta = await deep_research.start_run(user_id="6f1c2d3e-4a5b-4c6d-8e7f-90a1b2c3d4e5", query="A tide-table app",
                                         depth="fast", outcome="mobile_app")
    app = deep_research.Application(id="app-1", name="Tides", kind="android",
                                    location="/config/workspace/tides/app-debug.apk", description="Tide tables.",
                                    created_at=1.0)
    listeners[0](app)
    assert meta.get("application") == app.model_dump()


class FailsOnceModel(ScriptedModel):
    """The lead's first model call after its graph fails, as a provider's 503 would."""

    def __init__(self) -> None:
        super().__init__()
        self.failed = False

    async def stream(
        self,
        messages: Any,
        tool_specs: list[Any] | None = None,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamEvent]:
        if not self.failed and "graph" in {spec["name"] for spec in tool_specs or ()} and self.nodes:
            self.failed = True
            raise RuntimeError("503 Service Unavailable")
        async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
            yield event


@pytest.mark.asyncio
async def test_a_model_failure_respawns_the_lead_on_the_same_session(
    isolated: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = FailsOnceModel()
    leads: list[Agent] = []
    build = deep_research.build_squad_agent

    def capture(**kwargs: Any) -> Agent:
        leads.append(build(**kwargs))
        return leads[-1]

    monkeypatch.setattr(deep_research, "build_squad_agent", capture)
    monkeypatch.setattr(deep_research, "build_model", lambda *args, **kwargs: model)
    monkeypatch.setattr(deep_research, "resolve_selection", lambda *args: ("gemini", "scripted"))
    meta = await deep_research.start_run(user_id="u1", query="Grid storage", depth="fast")
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "completed" and model.failed and len(leads) == 2
    # The graph ran once: the fresh lead restored it from the session and went on from there.
    assert model.nodes == ["researcher", "writer"]
    assert any("toolResult" in block for message in leads[1].messages for block in message["content"])
    # The fresh lead was told why the last one stopped.
    assert describe(EventLoopException(RuntimeError("503 Service Unavailable"))) in json.dumps(leads[1].messages)


@pytest.mark.asyncio
async def test_a_spreadsheet_run_gives_its_grid_and_opens_as_a_document(
    isolated: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = ScriptedModel()
    monkeypatch.setattr(deep_research, "build_model", lambda *args, **kwargs: model)
    monkeypatch.setattr(deep_research, "resolve_selection", lambda *args: ("gemini", "scripted"))
    meta = await deep_research.start_run(user_id="u1", query="EV range by model", depth="fast", outcome="datagrid")
    session_id = meta["session_id"]
    run = await _wait_until_done("u1", session_id)
    assert run["status"] == "completed" and run["grid_json"] == ""
    assert model.nodes == ["researcher", "writer"]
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
    (deep_research.artifacts_dir(session_id) / "grid.json").write_text("{not json", encoding="utf-8")
    assert await deep_research.report_document(user_id="u1", session_id=session_id) is None


@pytest.mark.asyncio
async def test_the_report_becomes_document_html_with_workflow_blocks_and_inline_figures(
    isolated: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = ScriptedModel()
    monkeypatch.setattr(deep_research, "build_model", lambda *args, **kwargs: model)
    monkeypatch.setattr(deep_research, "resolve_selection", lambda *args: ("gemini", "scripted"))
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


def test_filter_event_keeps_documented_fields_through_nested_streams() -> None:
    agent_text = {"data": "Hello", "delta": {"text": "Hello"}, "agent": object()}
    nested = {
        "type": "multiagent_node_stream",
        "node_id": "research_swarm",
        "event": {"type": "multiagent_node_stream", "node_id": "researcher", "event": agent_text},
    }
    assert deep_research.filter_event(nested) == {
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
    assert deep_research.filter_event(sub) == {
        "tool_stream_event": {
            "tool_use": {"toolUseId": "t1", "name": "subagent", "input": {"task": "x"}},
            "data": {"reasoningText": "Hmm"},
        }
    }
    stop = {"type": "multiagent_node_stop", "node_id": "n", "node_result": NodeResult(result=Exception("boom"))}
    kept = deep_research.filter_event(stop)
    assert kept is not None and kept["node_result"] == NodeResult(result=Exception("boom")).to_dict()
    result = {"type": "multiagent_result", "result": MultiAgentResult(status=Status.COMPLETED)}
    assert deep_research.filter_event(result) == {
        "type": "multiagent_result",
        "result": MultiAgentResult(status=Status.COMPLETED).to_dict(),
    }
    assert deep_research.filter_event({"init_event_loop": True}) is None
    assert deep_research.filter_event({"event": {"messageStart": {"role": "assistant"}}}) is None


def _inner_events(events: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    for event in events:
        current: Any = event
        while isinstance(current, dict):
            yield current
            current = current.get("event")


#: ``asyncio.sleep`` as imported, since a test patches the module's ``sleep`` for Strands' retry backoff.
_sleep = asyncio.sleep


async def _wait_until_done(user_id: str, session_id: str) -> dict[str, object]:
    for _ in range(600):
        run = await deep_research.get_run(user_id=user_id, session_id=session_id)
        assert run is not None
        if not run["active"]:
            return run
        await _sleep(0.05)
    raise AssertionError("the run did not finish")


@pytest.mark.asyncio
async def test_a_run_streams_the_lead_and_its_graph_and_reopens_from_storage(
    isolated: None, scripted: ScriptedModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    meta = await deep_research.start_run(user_id="u1", query="Surface codes vs qLDPC", depth="fast", outcome="deck")
    assert meta["outcome"] == "deck"
    session_id = meta["session_id"]
    run = await _wait_until_done("u1", session_id)
    assert run["status"] == "completed", run["error"]
    assert scripted.nodes == ["researcher", "writer"]
    assert deep_research.OUTCOME_FILES["deck"] in scripted.lead_prompts[0]

    events = run["events"]
    assert isinstance(events, list)
    graph_events = [
        event["tool_stream_event"]["data"]
        for event in events
        if "tool_stream_event" in event
        and event["tool_stream_event"]["tool_use"]["name"] == "graph"
        and isinstance(event["tool_stream_event"]["data"], dict)
    ]
    graph_use = next(event["tool_stream_event"]["tool_use"] for event in events if "tool_stream_event" in event)
    assert graph_use["input"]["nodes"] == _NODES
    started = [event["node_id"] for event in graph_events if event.get("type") == "multiagent_node_start"]
    assert started == ["researcher", "writer"]
    flat = list(_inner_events(graph_events))
    assert any(event.get("data") == "writer done." for event in flat)
    # The graph tool keeps the graph's result for its tool result (``_AgentToolStreamer.stream``).
    assert [event["node_id"] for event in graph_events if event.get("type") == "multiagent_node_stop"] == started
    assert any(event.get("data") == "The run is done." for event in events)

    frames = [frame async for frame in deep_research.stream_events(user_id="u1", session_id=session_id, after=0)]
    assert len(frames) == len(events) + 1
    assert frames[0].startswith("id: 1\ndata: ")
    assert frames[-1].startswith("event: run\n")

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
    isolated: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage = RefusingStorage()
    monkeypatch.setattr(panel_storage, "_storage", storage)
    monkeypatch.setattr(deep_research, "_SAVE_INTERVAL_SECONDS", 0.0)
    started = asyncio.Event()
    model = ScriptedModel(started)

    def scripted(*_args: object, **_kwargs: object) -> ScriptedModel:
        return model

    def selection(*_args: object) -> tuple[str, str]:
        return ("gemini", "scripted")

    monkeypatch.setattr(deep_research, "build_model", scripted)
    monkeypatch.setattr(deep_research, "resolve_selection", selection)

    meta = await deep_research.start_run(user_id="u1", query="Surface codes vs qLDPC", depth="fast")
    session_id = meta["session_id"]
    storage.refusing = True
    started.set()
    seen = 0
    async with asyncio.timeout(10):
        async for _frame in deep_research.stream_events(user_id="u1", session_id=session_id):
            seen += 1
            if seen > 20:
                break
    assert storage.refused == 0

    storage.gate.set()
    run = await _wait_until_done("u1", session_id)
    assert run["status"] == "completed", run["error"]
    task = deep_research._RUNS[("u1", session_id)].task
    assert task is not None
    await task
    assert storage.refused == 1

    monkeypatch.setattr(deep_research, "_RUNS", {})
    reopened = await deep_research.get_run(user_id="u1", session_id=session_id)
    assert reopened is not None and reopened["status"] == "completed"


@pytest.mark.asyncio
async def test_cancel_stops_the_run_and_a_saved_active_run_reads_as_failed(
    isolated: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = asyncio.Event()
    monkeypatch.setattr(deep_research, "build_model", lambda *args, **kwargs: ScriptedModel(gate))
    monkeypatch.setattr(deep_research, "resolve_selection", lambda *args: ("gemini", "scripted"))

    meta = await deep_research.start_run(user_id="u1", query="Battery chemistry")
    session_id = meta["session_id"]
    await asyncio.sleep(0.2)
    cancelled = await deep_research.cancel_run(user_id="u1", session_id=session_id)
    assert cancelled is not None and cancelled["status"] == "cancelled" and not cancelled["active"]

    storage = panel_storage.get_user_session_storage("u1")
    saved = {**cancelled, "status": "running", "active": True}
    await storage.write(f"deep_research/runs/{session_id}/run.json", json.dumps(saved).encode())
    monkeypatch.setattr(deep_research, "_RUNS", {})
    reread = await deep_research.get_run(user_id="u1", session_id=session_id)
    assert reread is not None
    assert (reread["status"], reread["active"], reread["error"]) == (
        "failed",
        False,
        "The server stopped during this run.",
    )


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
        assert set(status) == {"available", "default_selection", "depths", "outcomes"}
        report = await client.get("/deep-research/runs/dr-files/artifacts/report.md")
        assert report.status_code == 200 and report.text == "# Report\n"
        assert (await client.get("/deep-research/runs/dr-files/artifacts/slides/")).text == "<html></html>"
        assert (await client.get("/deep-research/runs/dr-files/artifacts/%2E%2E/secret.txt")).status_code == 404
        download = await client.get("/deep-research/runs/dr-files/artifacts/report.md?download=true")
        assert download.headers["content-disposition"] == 'attachment; filename="report.md"'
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
        assert [(run["depth"], run["document_id"]) for run in listed.json()["runs"]] == [("medium", None)]
        opened = await client.get("/deep-research/runs/dr-legacy", params={"user_id": "u1"})
        assert opened.status_code == 200 and opened.json()["depth"] == "medium"


class FailingModel(ScriptedModel):
    """Fails every call, as a stalled provider does."""

    calls = 0

    async def stream(
        self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncIterator[StreamEvent]:
        del messages, tool_specs, system_prompt
        self.calls += 1
        raise RuntimeError("NIM container stalled")
        yield {}


@pytest.mark.asyncio
async def test_a_failing_model_gets_fresh_leads_until_the_run_is_stopped(
    isolated: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = FailingModel()
    monkeypatch.setattr(deep_research, "build_model", lambda *args, **kwargs: model)
    monkeypatch.setattr(deep_research, "resolve_selection", lambda *args: ("nim", "minimaxai/minimax-m3.1-flash"))
    meta = await deep_research.start_run(user_id="u1", query="Coachella Valley population health")
    while model.calls < 4:
        await _sleep(0.05)
    await deep_research.cancel_run(user_id="u1", session_id=meta["session_id"])
    run = await _wait_until_done("u1", meta["session_id"])
    assert run["status"] == "cancelled"


class FlakyTimeoutModel(ScriptedModel):
    """Fails ``fail_times`` calls with an ``httpx.ReadTimeout``-chained ``RuntimeError`` (matching an OpenAI-compatible model)."""

    def __init__(self, fail_times: int) -> None:
        super().__init__()
        self.remaining_failures = fail_times
        self.attempts = 0

    async def stream(
        self, messages: Any, tool_specs: list[Any] | None = None, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncIterator[StreamEvent]:
        self.attempts += 1
        if self.remaining_failures > 0:
            self.remaining_failures -= 1
            raise RuntimeError("NVIDIA NIM stream went silent") from httpx.ReadTimeout("timed out")
        async for event in super().stream(messages, tool_specs=tool_specs, system_prompt=system_prompt, **kwargs):
            yield event


@pytest.mark.asyncio
async def test_transient_timeout_retries_and_the_chosen_model_is_the_only_model(
    isolated: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_sleep = asyncio.sleep

    async def fast_sleep(_delay: float) -> None:
        await real_sleep(0)

    monkeypatch.setattr("strands.event_loop._retry.asyncio.sleep", fast_sleep)

    # 1. A transient timeout recovers in place via TimeoutRetryStrategy.
    flaky = FlakyTimeoutModel(fail_times=1)
    monkeypatch.setattr(deep_research, "build_model", lambda *args, **kwargs: flaky)
    monkeypatch.setattr(deep_research, "resolve_selection", lambda *args: ("nim", "minimaxai/minimax-m3.1-flash"))
    meta_retry = await deep_research.start_run(user_id="u1", query="Retry test")
    run_retry = await _wait_until_done("u1", meta_retry["session_id"])
    assert run_retry["status"] == "completed", run_retry["error"]
    assert flaky.nodes == ["researcher", "writer"]

    # 2. The research model is the chosen model alone, even with other providers configured.
    dead_nim = FailingModel()
    built: list[tuple[str, str]] = []

    def fake_build_model(
        provider: str, model_id: str, reasoning_effort: str | None = None, *, hosted_tools: bool = True,
    ) -> Model:
        assert hosted_tools is False
        built.append((provider, model_id))
        return dead_nim

    monkeypatch.setattr(deep_research, "build_model", fake_build_model)

    assert deep_research.build_research_model("nim", "minimaxai/minimax-m3.1-flash") is dead_nim
    assert built == [("nim", "minimaxai/minimax-m3.1-flash")]

    meta_failed = await deep_research.start_run(user_id="u1", query="No fallback test")
    while dead_nim.calls < 3:
        await real_sleep(0.05)
    await deep_research.cancel_run(user_id="u1", session_id=meta_failed["session_id"])
    await _wait_until_done("u1", meta_failed["session_id"])
    assert {provider for provider, _model in built} == {"nim"}


def test_squad_defaults_have_no_timeouts(isolated: None, scripted: ScriptedModel) -> None:
    """The graph and swarm the lead runs and programmatic_tool_caller impose no timeouts."""
    assert math.isinf(app_config.RON_DEEP_RESEARCH_EXECUTION_TIMEOUT)
    assert app_config.RON_DEEP_RESEARCH_NODE_TIMEOUT == float("inf")
    assert {"graph", "swarm"} <= set(_lead().tool_names)
