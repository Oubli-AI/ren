"""An agent's helpers: the harness's subagent, and use_skill, its copy with one preset per skill (core/use_skill.py)."""

import asyncio
from pathlib import Path
from typing import Any

import pytest
from strands.context_manager import ContextManager
from strands.multiagent import AgentSpec
from strands.vended_plugins.context_offloader import ContextOffloader
from strands.vended_plugins.goal import GoalLoop
from strands.vended_plugins.skills import Skill
from strands.vended_plugins.todos import Todos

from agent.api.core.use_skill import build_use_skill, library_skills, with_helpers, with_helpers_from_kwargs


def _skill(root: Path) -> Skill:
    folder = root / "tide-tables"
    (folder / "references").mkdir(parents=True)
    (folder / "scripts").mkdir()
    (folder / "SKILL.md").write_text("---\nname: tide-tables\ndescription: Read tide tables.\n---\n\nRead the tables.")
    (folder / "references" / "ogden-harbor.md").write_text("# Ogden harbor\nHigh tide is at noon.")
    (folder / "scripts" / "tides.py").write_text("print('noon')")
    return Skill.from_file(folder)


def test_the_skill_is_the_prompt_and_its_references_are_the_knowledge_base(tmp_path: Path) -> None:
    built: list[dict[str, Any]] = []
    parent = {"builtin_tools": {"*": False, "subagent": True, "shell": True}, "tools": [], "model": "m"}
    tool = build_use_skill(lambda **config: built.append(config) or config, parent, [_skill(tmp_path)])
    assert tool is not None and tool.tool_name == "use_skill"
    schema = tool.tool_spec["inputSchema"]["json"]["properties"]
    assert "tide-tables" in str(schema["agent_type"]) and "instructions" not in schema
    tool._builder(AgentSpec(agent_type="tide-tables"))
    config = built[0]
    assert config["system_prompt"] == "Read the tables."
    assert config["session"] is False and config["builtin_tools"]["shell"] is True
    store = config["memory"]["stores"][0]
    assert store.writable is False
    found = asyncio.run(store.search("Ogden high tide"))
    assert found and "noon" in found[0].content


def test_no_skill_means_no_tool_and_the_library_loads() -> None:
    assert build_use_skill(lambda **config: config, {"builtin_tools": {}}, []) is None
    assert {"pdf"} <= {skill.name for skill in library_skills()}
    assert "research" not in {skill.name for skill in library_skills()}


def test_a_helper_starts_no_helpers_and_works_in_a_conversation_of_its_own(tmp_path: Path) -> None:
    built: list[dict[str, Any]] = []
    tools, builtin = with_helpers(lambda **config: built.append(config) or config, {
        "model": "m", "tools": [], "builtin_tools": {"*": False, "shell": True, "subagent": True}, "context_manager": False,
        "plugins": [Todos(), ContextOffloader(), GoalLoop(goal="The page is live.")]}, [_skill(tmp_path)])
    # The agent has both helpers as tools, so the harness's own switch is off.
    assert [tool.tool_name for tool in tools] == ["use_skill", "subagent"]
    assert builtin == {"*": False, "shell": True, "subagent": False}
    for tool, role in zip(tools, ("tide-tables", "generalist"), strict=True):
        tool._builder(AgentSpec(agent_type=role))
    for helper in built:
        assert helper["tools"] == [] and helper["builtin_tools"] == builtin
        # The agent's goal and the store of its own results stay with it.
        assert [type(plugin) for plugin in helper["plugins"] if isinstance(plugin, (Todos, ContextOffloader, GoalLoop))] == [Todos]
    first, second = (helper["context_manager"] for helper in built)
    assert isinstance(first, ContextManager) and isinstance(second, ContextManager) and first is not second


@pytest.mark.parametrize(("builtin_tools", "on"), [
    (None, {"shell", "read", "write", "edit", "web_fetch", "programmatic_tool_caller"}),
    (["web_fetch", "subagent"], {"web_fetch"}),
    ({"shell": False}, {"read", "write", "edit", "web_fetch", "programmatic_tool_caller"}),
])
def test_a_portable_config_keeps_its_tools_and_gets_the_same_helpers(
    tmp_path: Path, builtin_tools: Any, on: set[str]
) -> None:
    kwargs = {"model": "m", "instructions": "x", **({} if builtin_tools is None else {"builtin_tools": builtin_tools})}
    tools, builtin = with_helpers_from_kwargs(lambda **config: config, kwargs, [_skill(tmp_path)])
    assert [tool.tool_name for tool in tools] == ["use_skill", "subagent"]
    assert {name for name, setting in builtin.items() if setting} == on
