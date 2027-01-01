"""use_skill: the harness subagent's copy with one preset per skill (core/use_skill.py)."""

import asyncio
import json
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from strands import tool
from strands.models.model import Model
from strands.multiagent import AgentSpec
from strands.vended_plugins.skills import Skill
from strands_harness import create_harness, defaults

from agent.api.core.panel_agent import context_manager
from agent.api.core.use_skill import build_use_skill, library_skills, with_use_skill
from agent.api.core.web_tools import research_agent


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


class Scripted(Model):
    """Calls the tools ``script`` gives for a conversation's first message, then answers. Keeps what a helper's calls returned."""

    def __init__(self, script: dict[str, dict[str, dict[str, str]]]) -> None:
        self.script = script
        self.helpers_results: dict[str, str] = {}

    def update_config(self, **config: Any) -> None:
        pass

    def get_config(self) -> dict[str, Any]:
        return {"model_id": "scripted", "context_window_limit": 1_000_000}

    async def structured_output(self, *args: Any, **kwargs: Any) -> AsyncIterator[Any]:
        raise NotImplementedError
        yield

    async def stream(self, messages: Any, *args: Any, **kwargs: Any) -> AsyncIterator[Any]:
        asked = messages[0]["content"][0]["text"]
        results = [block["toolResult"] for block in messages[-1]["content"] if "toolResult" in block]
        if asked == "Look it up":
            self.helpers_results |= {result["toolUseId"]: result["content"][0]["text"] for result in results}
        calls = {} if results else self.script[asked]
        yield {"messageStart": {"role": "assistant"}}
        for name, given in calls.items():
            yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": name, "name": name}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(given)}}}}
            yield {"contentBlockStop": {}}
        if not calls:
            yield {"contentBlockDelta": {"delta": {"text": "Done."}}}
            yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "tool_use" if calls else "end_turn"}}


@pytest.mark.parametrize(("setting", "depth"), [
    ({"max_depth": 1}, 1), (True, defaults.DEFAULT_SUBAGENT_MAX_DEPTH), (False, defaults.DEFAULT_SUBAGENT_MAX_DEPTH)])
def test_use_skill_goes_as_deep_as_the_agents_subagent(tmp_path: Path, setting: bool | dict[str, int], depth: int) -> None:
    (use_skill,) = with_use_skill(lambda **config: config, {"builtin_tools": {"*": False, "subagent": setting}}, [_skill(tmp_path)])
    assert use_skill._max_depth == depth


@pytest.mark.parametrize(("helper", "asks"), [
    ("subagent", ["subagent", "use_skill", "research_agent"]), ("use_skill", ["subagent", "research_agent"])])
def test_a_helper_starts_no_helpers_and_sets_big_results_aside(tmp_path: Path, helper: str, asks: list[str]) -> None:
    """Strands' own ``max_depth`` (https://strandsagents.com/docs/user-guide/harness/configure/subagents/, "Limit delegation
    depth"): at the limit it refuses every tool made with ``make_subagent``. And a helper manages its own context as its
    agent's setting says."""
    @tool
    def tide_table() -> str:
        """A long page."""
        return "high tide " * 20_000

    given = {"subagent": {"task": "Look it up"}, "use_skill": {"task": "Look it up", "agent_type": "tide-tables"},
             "research_agent": {"task": "Look it up"}}
    model = Scripted({"Plan the trip": {helper: given[helper]},
                      "Look it up": {**{name: given[name] for name in asks}, "tide_table": {}}})
    config: dict[str, Any] = {
        "model": model, "tools": [tide_table, research_agent()], "builtin_tools": {"*": False, "subagent": {"max_depth": 1}},
        "builtin_plugins": [], "skills": False, "caching": False, "background_tasks": False, "callback_handler": None,
        "context_manager": context_manager(model)}
    config["tools"] = with_use_skill(create_harness, config, [_skill(tmp_path)])
    agent = create_harness(**config, memory=False, session=False)
    assert "Done." in str(asyncio.run(agent.invoke_async("Plan the trip")))
    page = model.helpers_results.pop("tide_table")
    assert page.startswith("[Truncated: ") and page.endswith("[ref: tide_table]") and len(page) < 10_000
    assert model.helpers_results.keys() == set(asks)
    assert all(text.startswith("Delegation depth limit reached") for text in model.helpers_results.values())
