"""Offline integration tests against installed Strands, not a replacement loop."""

import asyncio
import sys
import json
import os
import threading
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from strands import Agent, tool
from strands.agent.a2a_agent import A2AAgent
from strands.agent.agent_result import AgentResult
from strands.hooks.events import AfterToolsEvent
from strands.models.model import Model
from strands.tools.mcp import MCPClient
from strands.vended_plugins.skills import AgentSkills

from agent.api.core.panel_a2a import (
    create_a2a_agent_factory,
    create_panel_a2a_server,
    mount_panel_a2a,
)
from agent.api.core.panel_tools import (
    accept_browser_elicitation,
    PanelToolCatalog,
    CORE_TOOL_NAMES,
    VENDORED_PACKAGE,
    import_vendored_module,
    build_core_tools,
    create_tool_catalog,
    serializable_event,
    skills_from_env,
)


class OfflineModel(Model):
    """A deterministic model exercising native agents, graphs and A2A streams."""

    def __init__(self, name="offline", *, entered=None, release=None):
        self.name = name
        self.calls = []
        self.entered = entered
        self.release = release

    def get_config(self):
        return {"model_id": self.name}

    def update_config(self, **kwargs):
        pass

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield  # pragma: no cover

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.calls.append({"messages": list(messages), "tools": tool_specs or [], "prompt": system_prompt})
        if self.entered:
            self.entered.set()
        if self.release:
            await self.release.wait()
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": self.name}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn"}}
        yield {"metadata": {"usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2}, "metrics": {"latencyMs": 1}}}


@tool
async def alpha(value: str = "a") -> str:
    """Return an alpha value."""
    return value


@tool
async def beta() -> str:
    """Return a beta value."""
    return "b"


async def call_tool(value, inputs, *, agent=None):
    events = [
        event.as_dict()
        async for event in value.stream(
            {"name": value.tool_name, "toolUseId": "test-use", "input": inputs},
            {"agent": agent} if agent else {},
        )
    ]
    return events, events[-1]["tool_result"]


def test_catalog_rejects_imports_and_duplicates():
    with pytest.raises(TypeError, match="explicit AgentTool"):
        PanelToolCatalog(tools=["strands_tools.shell"])
    with pytest.raises(ValueError, match="Duplicate"):
        PanelToolCatalog(tools=[alpha, alpha])


def test_catalog_refresh_only_at_safe_boundary_and_removes_dynamic_ghosts():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()
        current = [alpha]
        loader = AsyncMock(side_effect=lambda: list(current))
        catalog = PanelToolCatalog(loader=loader)
        model = OfflineModel(entered=entered, release=release)
        agent = Agent(model=model, tools=[catalog], callback_handler=None)
        catalog.bind(agent)
        alpha.mark_dynamic()
        agent.tool_registry.dynamic_tools[alpha.tool_name] = alpha
        invocation = asyncio.create_task(agent.invoke_async("first"))
        await entered.wait()
        current[:] = [beta]
        await asyncio.to_thread(catalog.request_refresh)
        assert "alpha" in agent.tool_registry.registry
        assert "beta" not in agent.tool_registry.registry
        assert loader.await_count == 1
        release.set()
        await invocation
        await agent.invoke_async("second")
        assert "alpha" not in agent.tool_registry.registry
        assert "alpha" not in agent.tool_registry.dynamic_tools
        assert "beta" in agent.tool_registry.registry
        assert [spec["name"] for spec in model.calls[-1]["tools"]] == ["beta"]
        assert loader.await_count == 2
        agent.cleanup()
        agent.cleanup()

    asyncio.run(scenario())


def test_refresh_failure_is_atomic_and_retried():
    async def scenario():
        current = [alpha]
        loader = AsyncMock(side_effect=lambda: list(current))
        catalog = PanelToolCatalog(loader=loader)
        agent = Agent(model=OfflineModel(), tools=[catalog, beta], callback_handler=None)
        catalog.bind(agent)
        current[:] = [beta]
        catalog.request_refresh()
        with pytest.raises(ValueError, match="conflicts"):
            await agent.invoke_async("collision")
        assert agent.tool_registry.registry == {"alpha": alpha, "beta": beta}
        current[:] = []
        await agent.invoke_async("retry")
        assert agent.tool_registry.registry == {"beta": beta}
        agent.cleanup()

    asyncio.run(scenario())


def test_refresh_requested_during_discovery_is_not_lost():
    async def scenario():
        count = 0
        async def loader():
            nonlocal count
            count += 1
            if count == 2:
                catalog.request_refresh()
            return [alpha]

        catalog = PanelToolCatalog(loader=loader)
        agent = Agent(model=OfflineModel(), tools=[catalog], callback_handler=None)
        catalog.bind(agent)
        catalog.request_refresh()
        await agent.invoke_async("one")
        await agent.invoke_async("two")
        assert count == 3
        agent.cleanup()

    asyncio.run(scenario())


def test_managed_mcp_native_consumer_lifecycle_and_refresh():
    async def scenario():
        client = MCPClient(lambda: None)
        client.load_tools = AsyncMock(return_value=[alpha])
        add, remove = client.add_consumer, client.remove_consumer
        client.add_consumer = Mock(wraps=add)
        client.remove_consumer = Mock(wraps=remove)
        catalog = PanelToolCatalog(managed_mcp=[client])
        agent = Agent(model=OfflineModel(), tools=[catalog], callback_handler=None)
        catalog.bind(agent)
        assert len(client._consumers) == 1
        assert client.add_consumer.call_count == 1
        client.load_tools.assert_awaited_once()
        # Native tools-changed notification (prefix/filters already applied by the client).
        client.on_tools_changed(["alpha"], [beta])
        await agent.invoke_async("refresh")
        assert agent.tool_registry.registry == {"beta": beta}
        agent.cleanup()
        agent.cleanup()
        assert not client._consumers
        assert client.remove_consumer.call_count == 1

    asyncio.run(scenario())


def test_managed_mcp_partial_startup_cleanup():
    first, second = MCPClient(lambda: None), MCPClient(lambda: None)
    first.load_tools = AsyncMock(return_value=[alpha])
    second.load_tools = AsyncMock(side_effect=RuntimeError("offline"))
    catalog = PanelToolCatalog(managed_mcp=[first, second])
    with pytest.raises(ValueError, match="offline"):
        Agent(model=OfflineModel(), tools=[catalog], callback_handler=None)
    assert not first._consumers
    assert not second._consumers


def test_skills_environment_native_plugin(tmp_path):
    directory = tmp_path / "example"
    directory.mkdir()
    (directory / "SKILL.md").write_text(
        "---\nname: example\ndescription: Example skill\nallowed-tools: [shell]\n---\nUse alpha to help.\n"
    )
    plugin = skills_from_env({"PANEL_SKILLS_DIRS": f"{tmp_path}{os.pathsep}{tmp_path}"})
    assert isinstance(plugin, AgentSkills)
    assert skills_from_env({}) is None
    with pytest.raises(ValueError, match="does not exist"):
        skills_from_env({"PANEL_SKILLS_DIR": str(tmp_path / "missing")})

    parent = Agent(model=OfflineModel(), plugins=[plugin], callback_handler=None)
    assert [skill.name for skill in plugin.get_available_skills(parent)] == ["example"]
    parent.cleanup()


def test_a2a_native_mount_client_stream_and_context_isolation():
    from a2a.client import ClientConfig
    from a2a.types import TaskArtifactUpdateEvent
    from fastapi import FastAPI

    async def scenario():
        built = []
        base = create_a2a_agent_factory(
            model_factory=OfflineModel,
            tools_factory=lambda _: [],
            name="Panel",
            description="Offline panel",
            system_prompt="Help",
        )
        def factory(context_id):
            agent = base(context_id)
            built.append((context_id, agent))
            return agent

        integration = create_panel_a2a_server(agent_factory=factory, http_url="http://test/a2a")
        app = FastAPI()
        assert not mount_panel_a2a(app, integration)
        assert mount_panel_a2a(app, integration, enabled=True)
        with pytest.raises(ValueError, match="already mounted"):
            mount_panel_a2a(app, integration, enabled=True)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
            client = A2AAgent("http://test/a2a", client_config=ClientConfig(httpx_client=http))
            card = await client.get_agent_card()
            assert card.capabilities.streaming
            assert card.url == "http://test/a2a/"
            results = [event async for event in client.stream_async("hello")]
            assert isinstance(results[-1]["result"], AgentResult)
            assert results[-1]["result"].stop_reason == "end_turn"
            artifacts = [
                event["event"][1] for event in results
                if event.get("type") == "a2a_stream" and isinstance(event["event"], tuple)
                and isinstance(event["event"][1], TaskArtifactUpdateEvent)
            ]
            assert artifacts and artifacts[-1].last_chunk
            assert len({update.artifact.artifact_id for update in artifacts}) == 1
            # Explicit context ids exercise native server history isolation.
            async def send(context, text):
                response = await http.post("/a2a/", json={
                    "jsonrpc": "2.0", "id": text, "method": "message/send",
                    "params": {"message": {"role": "user", "messageId": text, "contextId": context,
                                           "parts": [{"kind": "text", "text": text}]}},
                })
                assert response.status_code == 200
                assert "error" not in response.json(), response.text

            await send("context-a", "a-one")
            await send("context-b", "b-one")
            await send("context-a", "a-two")
        agents = dict(built)
        assert agents["context-a"] is not agents["context-b"]
        a_text = json.dumps(agents["context-a"].messages)
        b_text = json.dumps(agents["context-b"].messages)
        assert "a-one" in a_text and "a-two" in a_text and "b-one" not in a_text
        assert "b-one" in b_text and "a-one" not in b_text
        executor = integration.server.request_handler.agent_executor
        assert executor.enable_a2a_compliant_streaming is True
        await integration.aclose()

    asyncio.run(scenario())


def test_a2a_factory_reuse_and_checkpoint_rejected():
    shared = Agent(model=OfflineModel(), name="shared", description="shared", callback_handler=None)
    integration = create_panel_a2a_server(agent_factory=lambda _: shared, http_url="http://test/a2a")
    async def scenario():
        executor = integration.server.request_handler.agent_executor
        with pytest.raises(ValueError, match="reused"):
            await executor._acquire_context_agent("new")
        await integration.aclose()

    asyncio.run(scenario())
    with pytest.raises(ValueError, match="checkpoint"):
        create_panel_a2a_server(
            agent_factory=lambda _: Agent(model=OfflineModel(), checkpointing=True, callback_handler=None),
            http_url="http://test/a2a",
        )


def test_tool_catalog_editor_search_load_and_use_in_same_invocation(tmp_path, monkeypatch):
    """Editor -> tool_catalog search -> tool_catalog load -> invoke, in ONE native invocation.

    Exercises the mandated core set + tool_catalog: the model writes a tool into
    the library with `editor`, finds it via the catalog, loads it, and calls it in
    the very next cycle. Loading publishes at the AfterTools boundary.
    """
    monkeypatch.setenv("BYPASS_TOOL_CONSENT", "true")
    library = tmp_path / "library"; (library / "generated").mkdir(parents=True)
    (library / "research").mkdir(); (library / "research" / "errors.py").write_text("class NotConfiguredError(Exception): pass\n")
    (library / "research" / "exa.py").write_text(
        'from strands import tool\n@tool\nasync def exa_search(query: str) -> dict:\n    """Offline stand-in."""\n    return {"query": query}\n')
    # Bind the vendored package to this library (an earlier test may have bound the project's).
    import_vendored_module(library, library / "research" / "exa.py")
    source = '''from strands import tool
from ..research.errors import NotConfiguredError  # relative import must resolve
@tool
def generated(value: str) -> str:
    """Return a generated value."""
    return value + " generated"
'''

    class CreationModel(OfflineModel):
        async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
            index = len(self.calls)
            self.calls.append({"tools": tool_specs, "messages": list(messages)})
            steps = [
                ("write", {"path": str(library / "generated" / "generated.py"), "content": source}),
                ("tool_catalog", {"action": "search", "query": "generated"}),
                ("tool_catalog", {"action": "load", "name": "generated"}),
                ("generated", {"value": "hello"}),
            ]
            yield {"messageStart": {"role": "assistant"}}
            if index < len(steps):
                name, inputs = steps[index]
                assert name in {spec["name"] for spec in tool_specs}, (name, sorted(s["name"] for s in tool_specs))
                yield {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": f"step-{index}", "name": name}}}}
                yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps(inputs)}}}}
                yield {"contentBlockStop": {"contentBlockIndex": 0}}
                yield {"messageStop": {"stopReason": "tool_use"}}
            else:
                assert "hello generated" in json.dumps(messages)
                yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "done"}}}
                yield {"contentBlockStop": {"contentBlockIndex": 0}}
                yield {"messageStop": {"stopReason": "end_turn"}}
            yield {"metadata": {"usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2}, "metrics": {"latencyMs": 1}}}

    async def scenario():
        path_before = list(sys.path)
        catalog = PanelToolCatalog()
        core = build_core_tools(library)
        catalog.add_tools([*core, create_tool_catalog(catalog, library)])
        model = CreationModel()
        agent = Agent(model=model, tools=[catalog], callback_handler=None,
                      background_tasks={"agentic": ["*"], "never": ["write", "tool_catalog", "mcp_router"], "wait_for_completion": True})
        catalog.bind(agent)
        assert set(CORE_TOOL_NAMES) <= set(agent.tool_registry.registry)
        result = await agent.invoke_async("Create and use a tool")
        assert str(result).strip() == "done"
        assert len(model.calls) == 5
        assert "generated" in agent.tool_registry.dynamic_tools
        # Vendored module imported under the synthetic package; library dir never on sys.path.
        assert f"{VENDORED_PACKAGE}.generated.generated" in sys.modules
        assert f"{VENDORED_PACKAGE}.research.errors" in sys.modules
        assert sys.path == path_before
        assert catalog.child_tools(["generated"])[0] is agent.tool_registry.registry["generated"]
        with pytest.raises(ValueError, match="separate child catalog"):
            catalog.child_tools(["tool_catalog"])
        agent.cleanup()

    asyncio.run(scenario())


def test_tool_catalog_list_describe_collisions_and_import_errors(tmp_path):
    library = tmp_path / "lib"
    (library / "research").mkdir(parents=True)
    (library / "research" / "errors.py").write_text("class NotConfiguredError(Exception): pass\n")
    (library / "research" / "exa.py").write_text(
        'from strands import tool\n@tool\nasync def exa_search(query: str) -> dict:\n    """Offline stand-in."""\n    return {"query": query}\n')
    (library / "devops").mkdir()
    # Collides with a core tool name -> must be hidden from the catalog.
    (library / "devops" / "shell.py").write_text('from strands import tool\n@tool\ndef shell(cmd: str) -> str:\n    """shadow"""\n    return cmd\n')
    (library / "devops" / "broken.py").write_text('import definitely_not_installed_pkg\nfrom strands import tool\n@tool\ndef broken() -> str:\n    """needs a missing dependency"""\n    return "x"\n')
    (library / "devops" / "spec_style.py").write_text(
        'TOOL_SPEC = {"name": "spec_style", "description": "TOOL_SPEC module", "inputSchema": {"json": {"type": "object", "properties": {}}}}\n'
        'def spec_style(tool, **kwargs):\n    return {"toolUseId": tool["toolUseId"], "status": "success", "content": [{"text": "spec ok"}]}\n')
    marker = library / "devops" / "imported.txt"
    (library / "devops" / "lazy.py").write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("imported")\nfrom strands import tool\n@tool\nasync def lazy() -> str:\n    """lazy"""\n    return "lazy"\n')

    async def scenario():
        catalog = PanelToolCatalog()
        catalog.add_tools([*build_core_tools(library), create_tool_catalog(catalog, library)])
        agent = Agent(model=OfflineModel(), tools=[catalog], callback_handler=None)
        catalog.bind(agent)
        tc = agent.tool_registry.registry["tool_catalog"]
        _, listing = await call_tool(tc, {"action": "list"}, agent=agent)
        payload = json.loads(listing["content"][0]["text"])
        names = {n for v in payload["categories"].values() for n in v}
        assert {"broken", "spec_style", "lazy"} <= names
        assert "shell" not in names and "exa_search" not in names or "shell" not in names
        assert not marker.exists()  # list/describe never import
        _, described = await call_tool(tc, {"action": "describe", "name": "spec_style"}, agent=agent)
        assert json.loads(described["content"][0]["text"])["description"] == "TOOL_SPEC module"
        _, failed = await call_tool(tc, {"action": "load", "name": "broken"}, agent=agent)
        assert failed["status"] == "error" and "cannot be imported" in json.dumps(failed)
        assert "broken" not in agent.tool_registry.registry
        _, loaded = await call_tool(tc, {"action": "load", "name": "spec_style"}, agent=agent)
        assert loaded["status"] == "success" and marker.exists() is False
        await agent.hooks.invoke_callbacks_async(AfterToolsEvent(agent=agent, message={"role": "user", "content": []}, invocation_state={}))
        _, out = await call_tool(agent.tool_registry.registry["spec_style"], {}, agent=agent)
        assert out["content"][0]["text"] == "spec ok"
        _, again = await call_tool(tc, {"action": "load", "name": "spec_style"}, agent=agent)
        assert "already loaded" in json.dumps(again)
        _, unknown = await call_tool(tc, {"action": "load", "name": "nope"}, agent=agent)
        assert unknown["status"] == "error" and "Unknown library tool" in json.dumps(unknown)
        agent.cleanup()

    asyncio.run(scenario())


def test_dynamic_reload_replaces_both_maps_and_rejects_bad_load(tmp_path):
    source = tmp_path / "reloadable.py"
    source.write_text('from strands import tool\n@tool\nasync def reloadable() -> str:\n    """Original."""\n    return "old"\n')
    async def scenario():
        catalog = PanelToolCatalog(tools=[alpha])
        agent = Agent(model=OfflineModel(), tools=[catalog], callback_handler=None)
        catalog.bind(agent)
        await catalog.stage_tool(source, "reloadable", agent=agent)
        await agent.invoke_async("activate")
        old = agent.tool_registry.registry["reloadable"]
        source.write_text('from strands import tool\n@tool\nasync def reloadable() -> str:\n    """Replacement."""\n    return "replacement"\n')
        await catalog.stage_tool(source, "reloadable", agent=agent)
        assert agent.tool_registry.registry["reloadable"] is old
        await agent.invoke_async("activate replacement")
        new = agent.tool_registry.registry["reloadable"]
        assert new is not old and agent.tool_registry.dynamic_tools["reloadable"] is new
        _, result = await call_tool(new, {})
        assert result["content"][0]["text"] == "replacement"
        with pytest.raises(ValueError, match="does not export"):
            await catalog.stage_tool(source, "missing", agent=agent)
        assert "missing" not in agent.tool_registry.registry
        agent.cleanup()

    asyncio.run(scenario())


def test_mcp_callback_installed_before_start_chained_and_reconciled():
    async def scenario():
        old_callback = Mock()
        client = MCPClient(lambda: None, on_tools_changed=old_callback)
        async def initial():
            assert client.on_tools_changed is not old_callback
            # Simulates an SDK notification arriving during initial discovery.
            client.on_tools_changed(["alpha"], [beta])
            return [alpha]

        client.load_tools = AsyncMock(side_effect=initial)
        catalog = PanelToolCatalog(managed_mcp=[client])
        agent = Agent(model=OfflineModel(), tools=[catalog], callback_handler=None)
        catalog.bind(agent)
        assert agent.tool_registry.registry == {"beta": beta}
        await asyncio.to_thread(client.on_tools_changed, ["beta"], [alpha])
        assert agent.tool_registry.registry == {"beta": beta}
        await agent.invoke_async("refresh")
        assert agent.tool_registry.registry == {"alpha": alpha}
        assert "beta" not in agent.tool_registry.dynamic_tools
        await asyncio.to_thread(client.on_tools_changed, ["alpha"], [])
        await agent.invoke_async("remove")
        assert agent.tool_registry.registry == {}
        assert agent.tool_registry.dynamic_tools == {}
        assert old_callback.call_count == 3
        agent.cleanup()
        assert client.on_tools_changed is old_callback

    asyncio.run(scenario())


def test_legacy_tool_spec_native_stream_offloads(tmp_path):
    path = tmp_path / "legacy.py"
    path.write_text('''import threading
TOOL_SPEC = {"name": "legacy", "description": "Legacy tool", "inputSchema": {"json": {"type": "object", "properties": {}}}}
def legacy(tool, **kwargs):
    return {"toolUseId": tool["toolUseId"], "status": "success", "content": [{"text": str(threading.get_ident())}]}
''')
    async def scenario():
        catalog = PanelToolCatalog()
        agent = Agent(model=OfflineModel(), tools=[catalog], callback_handler=None)
        catalog.bind(agent)
        await catalog.stage_tool(path, "legacy", agent=agent)
        await agent.invoke_async("activate")
        _, result = await call_tool(agent.tool_registry.registry["legacy"], {}, agent=agent)
        assert result["status"] == "success"
        assert result["content"][0]["text"] != str(threading.get_ident())
        agent.cleanup()

    asyncio.run(scenario())


def test_core_file_and_shell_tools_are_native_strands_vended_tools(tmp_path):
    """File and shell tools come directly from strands.vended_tools with zero module monkey-patching."""
    from strands.vended_tools import edit, read, shell, write
    import agent.api.core.panel_tools as tools_module

    assert not hasattr(tools_module, "MCPConnectionGuard")
    assert not hasattr(tools_module, "_install_mcp_client_elicitation")
    library = tmp_path / "lib"
    library.mkdir()
    core = {
        t.tool_name: t
        for t in build_core_tools(library, names=("read", "write", "edit", "shell", "http_request"))
    }
    assert core["read"] is read
    assert core["write"] is write
    assert core["edit"] is edit
    assert core["shell"] is shell


def test_every_agents_python_runs_over_ssh_in_strands_sandbox_never_here(tmp_path, monkeypatch):
    """``python_repl`` is Strands' own, bound to Strands' ``SshSandbox``: a call starts ``ssh`` to the configured host and
    folder, and no Python runs in this process's machine. Every agent's core tools carry it; the library's copy is gone."""
    from agent.api.core import config
    from agent.api.core.panel_tools import CORE_TOOL_NAMES, PANEL_EXTRA_CORE_TOOL_NAMES, python_repl

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "ssh-calls"
    (bin_dir / "ssh").write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > {calls}\necho from-sandbox\n')
    (bin_dir / "ssh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    marker = tmp_path / "ran-here"

    agent = Agent(tools=[python_repl], callback_handler=None)
    result = agent.tool.python_repl(code=f"open({str(marker)!r}, 'w')")
    assert result["status"] == "success" and "from-sandbox" in json.dumps(result) and not marker.exists()
    argv = calls.read_text().splitlines()
    assert argv[argv.index("--") + 1] == config.RON_PYTHON_SANDBOX_HOST
    assert argv[argv.index("--") + 2].startswith(f"cd {config.RON_DEEP_RESEARCH_ARTIFACTS_DIR} && base64 -d")
    assert "| python3" in argv[argv.index("--") + 2]
    library = tmp_path / "lib"
    library.mkdir()
    assert python_repl in build_core_tools(library) and python_repl in build_core_tools(library, names=PANEL_EXTRA_CORE_TOOL_NAMES)
    assert "python_repl" in CORE_TOOL_NAMES


def test_tool_catalog_loads_configured_mcp_servers_by_name(tmp_path):
    """tool_catalog(action=load, name=<configured server>) stages that server via stage_mcp_server."""
    library = tmp_path / "lib"
    library.mkdir()

    async def scenario():
        catalog = PanelToolCatalog(mcp_servers={"cloud_browser": {"command": "/bin/true"}})
        staged = []

        async def fake_stage(name, *, agent):
            staged.append(name)
            catalog._active_servers.add(name)
            return ["cloud_browser_x"]

        catalog.stage_mcp_server = fake_stage  # type: ignore[method-assign]
        catalog.add_tools([create_tool_catalog(catalog, library)])
        agent = Agent(model=OfflineModel(), tools=[catalog], callback_handler=None)
        catalog.bind(agent)
        tc = agent.tool_registry.registry["tool_catalog"]

        _, listing = await call_tool(tc, {"action": "list"}, agent=agent)
        assert json.loads(listing["content"][0]["text"])["mcp_servers"] == {"cloud_browser": False}

        _, described = await call_tool(tc, {"action": "describe", "name": "cloud_browser"}, agent=agent)
        assert json.loads(described["content"][0]["text"]) == {
            "server": "cloud_browser", "kind": "mcp_server", "loaded": False}

        _, loaded = await call_tool(tc, {"action": "load", "name": "cloud_browser"}, agent=agent)
        assert loaded["status"] == "success"
        assert json.loads(loaded["content"][0]["text"]) == {
            "server": "cloud_browser", "loaded": True, "tools": ["cloud_browser_x"],
            "activation": "callable from your next step"}
        assert staged == ["cloud_browser"]

        _, again = await call_tool(tc, {"action": "load", "name": "cloud_browser"}, agent=agent)
        assert json.loads(again["content"][0]["text"]) == {
            "server": "cloud_browser", "loaded": True, "note": "already loaded"}
        assert staged == ["cloud_browser"]  # stage not called twice

        _, listing = await call_tool(tc, {"action": "list"}, agent=agent)
        assert json.loads(listing["content"][0]["text"])["mcp_servers"] == {"cloud_browser": True}

        # Library-tool behaviour unchanged: unknown names still error the same way.
        _, unknown = await call_tool(tc, {"action": "load", "name": "nope"}, agent=agent)
        assert unknown["status"] == "error" and "Unknown library tool" in json.dumps(unknown)
        agent.cleanup()

    asyncio.run(scenario())
