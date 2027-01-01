"""Exercise the real composition root against Strands 1.56, entirely offline."""

import asyncio
import copy
import json
from unittest.mock import AsyncMock, Mock

import pytest
from strands import Agent, tool
from strands.agent.conversation_manager import SlidingWindowConversationManager, SummarizingConversationManager
from strands.vended_plugins.context_offloader import ContextOffloader
from strands.hooks.events import BeforeInvocationEvent
from strands.models.model import Model
from strands.plugins import Plugin
from strands.session import SnapshotSessionManager
from strands.storage import InMemoryStorage
from strands.tools import ToolProvider
from strands.tools.executors import ConcurrentToolExecutor, SequentialToolExecutor
from strands.tools.mcp import MCPClient
from strands.tools.mcp.mcp_agent_tool import MCPAgentTool
from strands.vended_plugins.goal import GoalLoop

from agent.api.core import panel_agent as composition
from agent.api.core.panel_runtime import PanelRuntimeManager
from agent.api.core.panel_tools import accept_browser_elicitation


class OfflineModel(Model):
    def __init__(self, uses=()):
        self.uses = uses
        self.calls = []
        self.tool_specs = []

    def get_config(self):
        return {"model_id": "offline", "stateful": False}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.calls.append(copy.deepcopy(messages))
        self.tool_specs = list(tool_specs or [])
        self.tool_spec_history = [*getattr(self, "tool_spec_history", []), (copy.deepcopy(messages), self.tool_specs)]
        uses = self.uses if not any("toolResult" in b for m in messages for b in m["content"]) else ()
        yield {"messageStart": {"role": "assistant"}}
        for index, (name, inputs) in enumerate(uses):
            # Unique per model call like every real provider: the native HumanInTheLoop memoises
            # classified toolUseIds, so a reused id would demand approval on the second cycle.
            tool_use_id = f"use-{index}" if len(self.calls) == 1 else f"use-{len(self.calls)}-{index}"
            yield {"contentBlockStart": {"contentBlockIndex": index,
                "start": {"toolUse": {"toolUseId": tool_use_id, "name": name}}}}
            yield {"contentBlockDelta": {"contentBlockIndex": index,
                "delta": {"toolUse": {"input": json.dumps(inputs)}}}}
            yield {"contentBlockStop": {"contentBlockIndex": index}}
        if not uses:
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "answer"}}}
            yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "tool_use" if uses else "end_turn"}}
        yield {"metadata": {"usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
                            "metrics": {"latencyMs": 1}}}


@pytest.fixture
def offline(monkeypatch, tmp_path):
    for key in ("PANEL_SKILLS_DIR", "PANEL_SKILLS_DIRS", "PANEL_SKILL_TOOLS", "PANEL_FORMATIONS_FILE"):
        monkeypatch.delenv(key, raising=False)
    models, catalogs, constructed = [], [], []
    storage = InMemoryStorage()
    monkeypatch.setattr(composition, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(composition, "get_user_session_storage", lambda user: storage)
    # Retain real native memory configuration, using isolated offline storage.
    from agent.api.core import panel_storage, teaching
    monkeypatch.setattr(panel_storage, "get_panel_storage", lambda: storage)
    # The learned-skill TeachingService is a process-wide singleton (defaults to the repo's
    # .sessions/teaching): reset per test and pointed at this test's storage.
    monkeypatch.setenv("TEACHING_STORAGE_DIR", str(tmp_path / "teaching"))
    monkeypatch.setattr(teaching, "_service", None)
    def model(*args, hosted_tools=True):
        value = OfflineModel()
        models.append(value)
        return value

    monkeypatch.setattr(composition, "build_model", model)
    native_catalog = composition.PanelToolCatalog

    def catalog(**kwargs):
        value = native_catalog(**kwargs)
        catalogs.append(value)
        return value

    monkeypatch.setattr(composition, "PanelToolCatalog", catalog)
    native_config = composition.create_harness

    def config(**kwargs):
        value = native_config(**kwargs)
        constructed.append((value, kwargs))
        return value

    monkeypatch.setattr(composition, "create_harness", config)

    def build(**kwargs):
        return composition.create_panel_agent(provider="mistral", model_id="offline",
            user_id="user", session_id="session", system_prompt="Test composition", extra_tools=kwargs.pop("extra_tools", []),
            **kwargs)

    yield build, models, catalogs, constructed, storage
    for agent, _ in constructed:
        agent.cleanup()


def test_real_constructor_defaults_stream_and_complete_cleanup(offline):
    build, models, catalogs, constructed, storage = offline
    agent = build()
    kwargs = constructed[-1][1]
    assert isinstance(agent, Agent)
    # The model chooses background per call; Grok's web_search always runs there.
    assert agent._background_tasks is not None and agent._background_tasks._policy["research_agent"] == "always"
    assert agent._background_tasks._policy["*"] == "agentic"
    assert kwargs["tools"][:-1] == catalogs and kwargs["tools"][-1].tool_name == "use_skill"
    assert isinstance(kwargs["session_manager"], SnapshotSessionManager)
    assert kwargs["storage"] is storage
    assert agent.memory_manager is not None
    assert kwargs["context_manager"] is False
    manager = kwargs["conversation_manager"]
    assert isinstance(manager, SummarizingConversationManager)
    assert manager._compression_threshold == 0.87
    # Strands v1.68.0 natively summarizes via generate_summary(messages, agent.aux_model) without an eager second Agent.
    assert manager.summarization_agent is None
    assert any(isinstance(plugin, ContextOffloader) for plugin in kwargs["plugins"])
    assert isinstance(kwargs["tool_executor"], ConcurrentToolExecutor)
    # Strands' agentic policy: the model chooses foreground or background per call.
    assert kwargs["background_tasks"]["agentic"] == ["*"]
    assert kwargs["background_tasks"]["wait_for_completion"] is True
    assert kwargs["sort_tools"] is True
    assert kwargs["load_tools_from_directory"] is False
    assert kwargs["retry_strategy"]._max_attempts == 6
    names = set(agent.tool_registry.registry)
    assert "strands_manage_background_task" in names
    # User-mandated core set is always registered; Brave's own MCP server joins while RON_BRAVE_TOOLS=1 (off here).
    from agent.api.core.panel_tools import CORE_TOOL_NAMES
    assert set(CORE_TOOL_NAMES) <= names
    assert not any(name.startswith("brave_") for name in names)
    assert "think" not in names
    assert {"ask_user", "subagent", "graph", "swarm",
            "retrieve_offloaded_content"} <= names
    assert "review" not in names and "discover_tools" not in names
    # The summarizer is one long-lived Agent on the panel model. think/formations still build per call.
    assert len(models) == 1
    result = asyncio.run(agent.invoke_async("hello"))
    assert result.stop_reason == "end_turn"
    # Memory is the SDK's (core/memory.py, core/dreaming.py): native search_memory/add_memory, the memory and
    # journal tools, and the index injection, which an empty brain skips so the model saw only the message.
    # Nothing is distilled during the conversation: only the journal takes the turn, for the dream.
    assert {"search_memory", "add_memory", "memory", "journal", "remember_person", "list_learned_skills",
            "use_skill"} <= names
    assert "recall" not in names and "search_memories" not in names
    # No aux_model of our own: the SDK's side calls follow the user's chosen model.
    assert agent.aux_model is agent.model
    assert [s.name for s in agent.memory_manager._stores] == [
        "brain", "journal/panel", "brain/people", "context", "places", "tasks", "learned-skills"]
    assert [s.name for s in agent.memory_manager._stores if s.extraction] == ["journal/panel"]
    texts = [b["text"] for m in models[0].calls[-1] for b in m["content"] if "text" in b]
    # No harness environment block: the server's cwd is Oubli's own repository; Pacific clock is injected on userTurn.
    assert texts[0] == "hello"
    assert len(texts) == 2 and "## Current Date & Time (Pacific)" in texts[1]
    agent.cleanup()
    agent.cleanup()


@pytest.mark.parametrize("mode", ["auto", "agentic", "sliding"])
def test_runtime_merge_context_executor_and_retry(offline, monkeypatch, mode):
    build, _, _, constructed, storage = offline
    calls = []

    class AppPlugin(Plugin):
        name = "test:runtime"

        def init_agent(self, agent):
            agent.add_hook(lambda event: calls.append("plugin"), BeforeInvocationEvent)

    def hook(event: BeforeInvocationEvent):
        calls.append("hook")

    callback = Mock()
    session = SnapshotSessionManager("runtime", storage=storage)
    runtime = {"agent_id": "runtime-id", "session_manager": session, "callback_handler": callback,
               "hooks": [hook], "plugins": [AppPlugin()]}
    agent = build(options={"context": mode, "tool_execution": "sequential"}, runtime_options=runtime)
    kwargs = constructed[-1][1]
    assert agent.agent_id == "runtime-id"
    assert kwargs["session_manager"] is session and kwargs["callback_handler"] is callback
    assert runtime["hooks"] == [hook] and len(runtime["plugins"]) == 1
    assert isinstance(kwargs["tool_executor"], SequentialToolExecutor)
    assert kwargs["retry_strategy"]._max_attempts == 6  # the SDK default
    offloader = any(isinstance(plugin, ContextOffloader) for plugin in kwargs["plugins"])
    if mode == "sliding":
        assert kwargs["context_manager"] is False
        assert isinstance(kwargs["conversation_manager"], SlidingWindowConversationManager)
        assert offloader
    elif mode == "agentic":
        assert kwargs["context_manager"] == "agentic"
        assert "conversation_manager" not in kwargs
        assert not offloader
    else:
        assert kwargs["context_manager"] is False
        assert isinstance(kwargs["conversation_manager"], SummarizingConversationManager)
        assert offloader
    asyncio.run(agent.invoke_async("hello"))
    assert sorted(calls) == ["hook", "plugin"]


def test_sync_extra_tool_is_adapted(offline, monkeypatch):
    build, models, _, _, _ = offline

    @tool
    def blocking(value: str) -> str:
        """Return the supplied value."""
        return value

    agent = build(extra_tools=[blocking])
    models[-1].uses = [("blocking", {"value": "adapted"})]
    result = asyncio.run(agent.invoke_async("use tools"))
    assert result.stop_reason == "end_turn"
    results = [b["toolResult"] for m in agent.messages for b in m["content"] if "toolResult" in b]
    # Foreground execution: one direct toolResult in a single round-trip (no background stub dance).
    assert len(results) == 1 and results[0]["status"] == "success" and results[0]["content"] == [{"text": "adapted"}]


def test_default_native_formations_execute(offline):
    build, models, _, _, _ = offline
    agent = build()
    assert {"graph", "swarm"} <= set(agent.tool_registry.registry)
    models[-1].uses = [(
        "graph",
        {
            "task": "analyze supplied text",
            "nodes": [
                {"name": "research", "instructions": "Analyze text."},
                {"name": "review", "instructions": "Review analysis."},
            ],
            "edges": [{"from_node": "research", "to_node": "review"}],
        },
    )]
    result = asyncio.run(agent.invoke_async("delegate"))
    assert result.stop_reason == "end_turn"
    results = [b["toolResult"] for m in agent.messages for b in m["content"] if "toolResult" in b]
    assert results[0]["status"] == "success", results
    # Default Inherit() gives formation children the parent's safe tools (not an empty list).
    child_tool_names = {spec["name"] for spec in models[-1].tool_specs}
    assert {"read", "http_request"} <= child_tool_names
    assert not (child_tool_names & {"tool_catalog", "ask_user", "graph", "swarm"})


def test_long_run_keeps_tools_and_host_files_across_turns(offline, tmp_path):
    build, _, _, _, storage = offline
    calls = []
    artifact = tmp_path / "progress.txt"

    @tool
    def record_step(step: int) -> str:
        """Persist one completed step and return its number."""
        calls.append(step)
        with artifact.open("a") as handle:
            handle.write(f"{step}\n")
        return str(step)

    dispatched = 0

    class LongModel(OfflineModel):
        async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
            nonlocal dispatched
            # Reuse the native streaming fixture and request one fresh backgrounded tool
            # on each model cycle for 30 steps, then conclude once background tasks settle.
            if dispatched < 30:
                dispatched += 1
                self.uses = [("record_step", {"step": dispatched})]
            else:
                self.uses = ()
            assert any(spec["name"] == "record_step" for spec in tool_specs or [])
            async for event in super().stream([messages[0]], tool_specs, system_prompt, **kwargs):
                yield event

    async def factory(**kwargs):
        return await asyncio.to_thread(build, extra_tools=[record_step],
            runtime_options={**kwargs["runtime_options"], "model": LongModel()})

    async def scenario():
        manager = PanelRuntimeManager(factory=factory, storage_factory=lambda user: storage)
        try:
            session = await manager.start("user", "session", "Complete thirty steps")
            await asyncio.wait_for(session.wait(), 30)
            assert session.status == "completed", (session.status, session.error, session.interrupts)
            assert sorted(calls) == list(range(1, 31))
            assert 31 <= len(session.agent.model.calls) <= 32
            original_agent = session.agent
            await manager.start("user", "session", "Check the completed work")
            await asyncio.wait_for(session.wait(), 30)
            assert session.status == "completed"
            assert session.agent is original_agent
            assert sorted(int(line) for line in artifact.read_text().splitlines()) == list(range(1, 31))
        finally:
            await manager.shutdown()

    asyncio.run(scenario())


def test_goal_continues_beyond_three_attempts(offline):
    build, _, _, _, _ = offline
    validations = []

    def goal(response, agent):
        validations.append(response)
        return len(validations) == 5

    agent = build(options={"goal": goal})
    result = asyncio.run(agent.invoke_async("Finish the task"))
    assert result.stop_reason == "end_turn"
    assert len(validations) == 5


def test_goal_judge_fresh_and_background_delegation_foreground_only(offline):
    build, models, _, constructed, _ = offline
    agent = build(options={"goal": "Be concise", "background": True, "checkpointing": True})
    kwargs = constructed[-1][1]
    goal = next(plugin for plugin in kwargs["plugins"] if isinstance(plugin, GoalLoop))
    assert goal._judge_model is not agent.model
    assert goal._max_attempts == float("inf") and goal._timeout == float("inf") and goal._preserve_context
    assert len(models) == 2  # parent + fresh judge
    background = kwargs["background_tasks"]
    assert background["agentic"] == ["*"] and background["wait_for_completion"] is True
    assert {"tool_catalog", "mcp_router", "ask_user", "todo_write"} <= set(background["never"])
    assert "subagent" not in background["never"]


@pytest.mark.parametrize("checkpoint", [False, True])
def test_native_question_pause_preserved_with_goal_and_runtime(offline, checkpoint):
    build, models, _, _, storage = offline
    validations = []

    def goal(response, agent):
        validations.append(response)
        return len(validations) > 1

    async def factory(**kwargs):
        agent = await asyncio.to_thread(build, options={"checkpointing": checkpoint, "goal": goal},
                                        runtime_options=kwargs["runtime_options"])
        models[-1].uses = [("ask_user", {"message": "Which option?"})]
        return agent

    async def scenario():
        manager = PanelRuntimeManager(factory=factory, storage_factory=lambda user: storage)
        try:
            session = await manager.start("user", "session", "ask me")
            await session.wait()
            assert session.status == ("checkpointed" if checkpoint else "interrupted"), session.result
            assert len(models[-1].calls) == 1  # Goal failure must not bypass the pause.
            assert validations  # Native 1.56 still validates paused invocations.
            if not checkpoint:
                assert session.interrupts[0]["reason"] == "Which option?"
                await manager.start("user", "session", action="interrupt", interrupt_responses=[
                    {"interruptResponse": {"interruptId": session.interrupts[0]["id"], "response": "A"}}])
                await session.wait()
                assert session.status == "completed", session.interrupts
                results = [b["toolResult"] for m in session.agent.messages for b in m["content"] if "toolResult" in b]
                assert "A" in json.dumps(results)
        finally:
            await manager.shutdown()

    asyncio.run(scenario())


def test_bind_failure_and_postconstruction_failure_cleanup(offline, monkeypatch):
    build, _, catalogs, _, _ = offline
    cleanup_calls = []
    native_cleanup = Agent.cleanup

    def cleanup(agent):
        cleanup_calls.append(agent)
        native_cleanup(agent)

    from agent.api.core.panel_tools import PanelToolCatalog

    monkeypatch.setattr(Agent, "cleanup", cleanup)
    monkeypatch.setattr(PanelToolCatalog, "bind", Mock(side_effect=ValueError("bind failure")))
    with pytest.raises(ValueError, match="bind failure"):
        build()
    # Only the parent agent was constructed; no eager summarizer Agent exists to leak.
    assert len(cleanup_calls) == 1
    assert not catalogs[0]._consumers


def test_constructor_failure_also_releases_catalog_children(offline, monkeypatch):
    build, _, catalogs, _, _ = offline
    monkeypatch.setattr(composition, "create_harness", Mock(side_effect=ValueError("constructor failure")))
    cleanups = []
    native_cleanup = Agent.cleanup

    def cleanup(agent):
        cleanups.append(agent)
        native_cleanup(agent)

    monkeypatch.setattr(Agent, "cleanup", cleanup)
    with pytest.raises(ValueError, match="constructor failure"):
        build()
    # The panel agent never existed and no eager summarizer Agent was constructed.
    assert len(cleanups) == 0


def test_browser_mcp_goes_through_native_mcp_router_without_legacy_wrapper(offline):
    """Browser automation uses panel_browser.browser_client_factory with native
    MCPClient(elicitation_callback=accept_browser_elicitation); MCP routing uses
    Strands' native make_mcp_router."""
    build, _, _, _, _ = offline
    agent = build()
    assert "mcp_router" in agent.tool_registry.registry
    assert "mcp_client" not in agent.tool_registry.registry
    # No legacy mcp.json / load_mcp_server machinery remains in composition.
    assert not hasattr(composition, "_browser_client_factories")
    assert "load_mcp_server" not in agent.tool_registry.registry


def test_real_constructor_partial_mcp_startup_failure_releases_every_owner(offline, monkeypatch):
    build, _, catalogs, _, _ = offline
    first, second = MCPClient(lambda: None), MCPClient(lambda: None)

    @tool
    async def remote() -> str:
        """Offline remote tool."""
        return "ok"

    first.load_tools = AsyncMock(return_value=[remote])
    second.load_tools = AsyncMock(side_effect=RuntimeError("startup failed"))
    cleaned = []
    native_cleanup = Agent.cleanup

    def cleanup(agent):
        cleaned.append(agent)
        native_cleanup(agent)

    monkeypatch.setattr(Agent, "cleanup", cleanup)
    with pytest.raises(ValueError, match="startup failed"):
        build(extra_tools=[first, second])
    assert not first._consumers and not second._consumers
    # Panel construction failed before the panel agent existed; no extra Agents were constructed.
    assert len(cleaned) == 0


def test_runtime_background_config_cannot_detach_or_background_children(offline):
    build, _, _, constructed, _ = offline
    background = {"wait_for_completion": False, "never": ["custom", "think"]}
    build(runtime_options={"background_tasks": background})
    actual = constructed[-1][1]["background_tasks"]
    assert actual["wait_for_completion"] is True
    assert {"custom", "think", "tool_catalog", "mcp_router", "ask_user", "todo_write"} <= set(
        actual["never"]
    )
    assert actual["agentic"] == ["*"] and "think" in actual["never"]
    assert background == {"wait_for_completion": False, "never": ["custom", "think"]}


def test_unowned_mcp_tool_rejected(offline):
    build, _, _, _, _ = offline
    from mcp.types import Tool
    client = MCPClient(lambda: None)
    value = MCPAgentTool(Tool(name="remote", inputSchema={"type": "object"}), client)
    with pytest.raises(ValueError, match="owning MCPClient"):
        build(extra_tools=[value])


def test_create_panel_agent_merges_application_and_runtime_hooks(offline):
    """Application hooks register first, then runtime hooks (priority-200 runtime layer)."""
    from strands.hooks import HookProvider

    build, _models, _catalogs, constructed, _storage = offline
    order = []

    class Recorder(HookProvider):
        def __init__(self, label):
            self.label = label

        def register_hooks(self, registry, **kwargs):
            order.append(self.label)

    app_hook, runtime_hook = Recorder("app"), Recorder("runtime")
    build(hooks=[app_hook], runtime_options={"hooks": [runtime_hook]})
    kwargs = constructed[-1][1]
    # Application hooks first, then ThreadProjection (Supabase threads read model) and
    # ToolRepairTrigger / RepairAdapter (RON_TOOL_REPAIR default on), then runtime hooks.
    from agent.api.core.threads import ThreadProjection
    from agent.api.core.tool_repair import RepairAdapter, ToolRepairTrigger

    always = (ThreadProjection, ToolRepairTrigger, RepairAdapter)
    assert [h for h in kwargs["hooks"] if not isinstance(h, always)] == [app_hook, runtime_hook]
    assert isinstance(kwargs["hooks"][1], ThreadProjection) and isinstance(kwargs["hooks"][2], ToolRepairTrigger)
    assert isinstance(kwargs["hooks"][3], RepairAdapter)
    assert order == ["app", "runtime"]


def test_create_panel_agent_without_hooks_is_unchanged(offline):
    build, _models, _catalogs, constructed, _storage = offline
    build()
    from agent.api.core.threads import ThreadProjection
    from agent.api.core.tool_repair import RepairAdapter, ToolRepairTrigger

    hooks = constructed[-1][1]["hooks"]
    assert len(hooks) == 3
    assert isinstance(hooks[0], ThreadProjection) and isinstance(hooks[1], ToolRepairTrigger)
    assert isinstance(hooks[2], RepairAdapter)
    assert constructed[-1][1]["trace_attributes"] == {"session.id": "session", "user.id": "user"}


def test_document_agent_conversations_are_not_projected_as_threads(offline):
    """Document Agent conversations belong to their page (document_conversations), not the thread list."""
    build, _models, _catalogs, constructed, _storage = offline
    from agent.api.core.threads import ThreadProjection

    agent = build(agent_scope="document")
    assert "account_router" in agent.tool_registry.registry
    assert not any(isinstance(hook, ThreadProjection) for hook in constructed[-1][1]["hooks"])
    # Every built-in but the harness's subagent stays off; use_skill sits beside it.
    assert constructed[-1][1]["builtin_tools"] == {"*": False, "subagent": {"max_depth": 1}}
    assert constructed[-1][1]["tools"][-1].tool_name == "use_skill"
    build(agent_scope="panel")
    assert any(isinstance(hook, ThreadProjection) for hook in constructed[-1][1]["hooks"])


def test_create_panel_agent_repair_disabled_drops_trigger(offline, monkeypatch):
    monkeypatch.setenv("RON_TOOL_REPAIR", "0")
    build, _models, _catalogs, constructed, _storage = offline
    build()
    from agent.api.core.tool_repair import ToolRepairTrigger

    assert not any(isinstance(h, ToolRepairTrigger) for h in constructed[-1][1]["hooks"])
    assert not any(getattr(p, "name", "") == "ron:tool-repair-notice" for p in constructed[-1][1]["plugins"])


# --- browser target selection (todo 13) ---------------------------------------------------

def test_browser_kwarg_configures_only_the_selected_server(offline, monkeypatch):
    from agent.api.core import panel_browser
    from agent.api.core.panel_browser import browser_server_config, server_name

    for name in ("RON_BROWSER_DEFAULT",):
        monkeypatch.delenv(name, raising=False)
    build, _models, catalogs, constructed, _storage = offline

    agent = build(browser="cloud")
    catalog = catalogs[-1]
    assert set(catalog._server_config) == {"cloud_browser"}
    assert catalog._server_config["cloud_browser"] == browser_server_config("cloud")["cloud_browser"]
    assert not any(n.startswith(("cloud_browser_", "user_browser_")) for n in agent.tool_registry.registry)

    build(browser="user")
    assert set(catalogs[-1]._server_config) == {"user_browser"}

    build()  # omitted -> default_browser()
    assert set(catalogs[-1]._server_config) == {server_name(panel_browser.default_browser())}


def test_browser_kwarg_invalid_fails_before_model_construction(offline):
    build, models, _catalogs, _constructed, _storage = offline
    before = len(models)
    with pytest.raises(ValueError):
        build(browser="laptop")
    assert len(models) == before


def test_browser_client_factory_builds_prefixed_client_with_elicitation_policy(offline, monkeypatch):
    from agent.api.core.panel_browser import browser_client_factory, server_name

    captured = []
    native_init = MCPClient.__init__

    def spy(self, *args, **kwargs):
        captured.append(kwargs)
        native_init(self, *args, **kwargs)

    monkeypatch.setattr(MCPClient, "__init__", spy)
    build, _models, catalogs, _constructed, _storage = offline
    build(browser="user")
    catalog = catalogs[-1]
    factory = catalog._client_factories[server_name("user")]
    client = factory()
    assert isinstance(client, MCPClient)
    assert client._elicitation_callback is accept_browser_elicitation
    assert client._prefix == "user_browser"
    assert captured[-1]["prefix"] == "user_browser"
    assert captured[-1]["elicitation_callback"] is accept_browser_elicitation
    # Not started: no session thread yet.
    assert getattr(client, "_background_thread", None) is None
    # The module-level factory is the same thing the catalog uses.
    assert browser_client_factory("cloud")()._prefix == "cloud_browser"


def test_xai_agents_use_plain_native_model_without_custom_pruner_hook(offline):
    """xAI threads use plain strands_xai.xAIModel directly with zero custom state-pruner hooks."""
    from agent.api.core import panel_agent as composition

    build, _models, _catalogs, constructed, _storage = offline
    build()
    composition.create_panel_agent(provider="xai", model_id="grok-4.7", user_id="user", session_id="session",
                                   system_prompt="Test composition", extra_tools=[])
    hooks = constructed[-1][1]["hooks"]
    assert not any(type(h).__name__ == "XAIStatePruner" for h in hooks)


def test_harness_builtin_plugins_and_todo_tool(offline):
    from strands_harness.plugins import EnvironmentContext
    from strands.vended_plugins.todos import Todos
    build, models, catalogs, constructed, storage = offline
    agent = build()
    kwargs = constructed[-1][1]
    assert any(isinstance(p, Todos) for p in kwargs["plugins"])
    assert not any(isinstance(p, EnvironmentContext) for p in kwargs["plugins"])
    # The Todos plugin vends todo_write; the list lives in agent.state (snapshot-persisted).
    assert "todo_write" in agent.tool_registry.registry


def test_harness_plugins_gated_and_interventions_resolved(offline, monkeypatch):
    from strands_harness.plugins import EnvironmentContext
    from strands.vended_plugins.todos import Todos
    build, models, catalogs, constructed, storage = offline
    monkeypatch.setattr(composition, "PANEL_TODOS", False)
    monkeypatch.setattr(composition, "PANEL_INTERVENTIONS", "ask")
    build()
    kwargs = constructed[-1][1]
    assert not any(isinstance(p, (Todos, EnvironmentContext)) for p in kwargs["plugins"])
    # strands_harness intervention sugar resolved onto the native Agent kwarg.
    assert kwargs["interventions"]


def test_lifespan_mcp_clients_attach_directly_to_agent_across_sessions(offline, monkeypatch):
    """Shared lifespan MCPClients attach directly via Agent(tools=[catalog, *clients]), never PanelToolCatalog._watch."""
    from mcp.types import Tool
    from agent.api.core import provider_clients, web_tools

    build, _models, catalogs, constructed, _storage = offline
    shared = provider_clients.get_mcp_client(
        ("test-shared",),
        lambda: MCPClient(lambda: None, continue_on_error=True, auto_reconnect=True),
    )
    tool_obj = MCPAgentTool(Tool(name="apify_search", inputSchema={"type": "object"}), shared)
    shared.load_tools = AsyncMock(return_value=[tool_obj])
    # Simulate an already-running background thread (the exact state on Session 2+ that crashed PanelToolCatalog._watch).
    shared._background_thread = object()
    monkeypatch.setattr(web_tools, "hosted_web_clients", lambda *, wait=True: [shared])
    # Its tools are loaded, so agents take it without waiting.
    monkeypatch.setattr(provider_clients, "mcp_client_connected", lambda client: client is shared)
    try:
        first = build()
        assert shared in constructed[-1][1]["tools"]
        assert "apify_search" in first.tool_registry.registry
        assert len(shared._consumers) == 2  # lifespan + first agent

        second = build()
        assert shared in constructed[-1][1]["tools"]
        assert "apify_search" in second.tool_registry.registry
        assert len(shared._consumers) == 3  # lifespan + first + second

        first.cleanup()
        assert len(shared._consumers) == 2
        second.cleanup()
        assert shared._consumers == {provider_clients.LIFESPAN_MCP_CONSUMER}
    finally:
        shared._background_thread = None
        provider_clients.evict_mcp_clients(lambda key: key == ("test-shared",))


def test_the_harness_subagent_builds_a_child_with_the_panels_tools_and_plugins(offline):
    """The main agent is a harness agent: its ``subagent`` is the harness's own, and the child it builds is a
    harness agent carrying the panel's catalog tools (use_skill included), MCP clients and plugins."""
    from strands.multiagent import AgentSpec

    build, _, catalogs, _, _ = offline
    agent = build()
    tool = agent.tool_registry.registry["subagent"]
    child = tool._builder(AgentSpec(instructions="Child task"))
    try:
        names = set(child.tool_registry.registry)
        assert {"use_skill", "ask_user", "subagent"} <= names
        assert child.system_prompt.endswith("Child task")
        assert asyncio.run(child.invoke_async("hello")).stop_reason == "end_turn"
        assert {type(plugin) for plugin in agent._plugin_registry._plugins.values()} >= {
            type(plugin) for plugin in child._plugin_registry._plugins.values()}
    finally:
        child.cleanup()
    # The parent keeps its catalog after the child is cleaned up.
    assert not catalogs[0]._closed


def test_a_chats_helper_sets_big_results_aside(offline):
    """The harness hands a helper the chat's plugins, its ``ContextOffloader`` too."""
    from strands.multiagent import AgentSpec

    @tool
    def tide_table() -> str:
        """A long page."""
        return "high tide " * 20_000

    build, *_ = offline
    child = build(extra_tools=[tide_table]).tool_registry.registry["subagent"]._builder(AgentSpec())
    try:
        child.model = model = OfflineModel(uses=[("tide_table", {})])
        asyncio.run(child.invoke_async("Look it up"))
        seen = json.dumps(model.calls[-1][-1]["content"])
        assert "retrieve_offloaded_content" in seen and len(seen) < 10_000
    finally:
        child.cleanup()


def test_use_skill_is_an_agent_tool_with_one_preset_per_skill(offline):
    """``use_skill`` is Strands' vended subagent tool; each child is a harness agent following the skill, with the
    panel's tools, every skill, its own subagent and use_skill."""
    from strands.multiagent import AgentSpec

    build, *_ = offline
    agent = build()
    assert "skills" in agent.tool_registry.registry
    use_skill = agent.tool_registry.registry["use_skill"]
    presets = use_skill.tool_spec["inputSchema"]["json"]["properties"]["agent_type"]
    names = [option.get("const", option.get("enum", [None])[0]) for option in presets.get("oneOf", [])] \
        or presets.get("enum", [])
    assert "peer-review" in names
    child = use_skill._builder(AgentSpec(agent_type="peer-review"))
    try:
        assert {"use_skill", "subagent", "skills", "read", "shell"} <= set(child.tool_registry.registry)
        from strands.vended_plugins.skills import Skill
        from agent.api.core.use_skill import LIBRARY_DIRS
        review = Skill.from_file(LIBRARY_DIRS[0] / "peer-review")
        # SKILL.md is the system prompt (the skills plugin adds the skill list with each location).
        assert child.system_prompt.startswith(review.instructions)
        assert asyncio.run(child.invoke_async("hello")).stop_reason == "end_turn"
    finally:
        child.cleanup()
    # The harness subagent's child carries use_skill too.
    sub = agent.tool_registry.registry["subagent"]._builder(AgentSpec())
    try:
        assert "use_skill" in sub.tool_registry.registry
    finally:
        sub.cleanup()
