"""use_skill: the harness subagent's copy with one preset per skill (core/use_skill.py)."""

import asyncio
from pathlib import Path
from typing import Any

from strands.multiagent import AgentSpec
from strands.vended_plugins.skills import Skill

from agent.api.core.use_skill import build_use_skill, library_skills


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
