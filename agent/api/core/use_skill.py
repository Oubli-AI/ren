"""The ``use_skill`` agent tool every Ren agent carries.

A copy of the harness's own ``subagent`` tool (``strands_harness/tools/subagent.py``, ``build_default_subagent``,
harness 0.6.0) with the minimal edits for skills, marked ``# use_skill:``:

* the tool is named ``use_skill`` and has one preset per skill (``agent_type``), Strands' Agent Skills
  (``strands.vended_plugins.skills.Skill``, loaded from each ``SKILL.md`` folder);
* the chosen skill's ``SKILL.md`` body is the child's system prompt;
* the skill's ``references/`` folder is the child's knowledge base: a read-only Strands ``FileMemoryStore`` on that
  folder (``LocalFileStorage.namespace``), searched with ``search_memory`` and injected each turn;
* the skill's code (``scripts/``) runs with the child's shell; the ``AgentSkills`` plugin it inherits lists each
  skill's location.

Agents as tools: https://strandsagents.com/docs/user-guide/sdk/multi-agent/agents-as-tools/ ; the vended subagent
tool: https://strandsagents.com/docs/user-guide/sdk/tools/vended-tools/subagent/ ; the harness subagent:
https://strandsagents.com/docs/user-guide/harness/configure/subagents/ .
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from strands.context_manager import ContextManager
from strands.multiagent import AgentSpec, Choice, Fixed, Preset
from strands.storage import LocalFileStorage
from strands.tools.mcp import MCPClient
from strands.types.tools import AgentTool
from strands.vended_memory_stores.file_memory_store import FileMemoryStore
from strands.vended_plugins.skills import Skill
from strands.vended_tools.subagent import make_subagent
from strands_harness import defaults

from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.retry_policy import RunBudgetHook

if TYPE_CHECKING:
    from strands import Agent

#: Ren's own skill library (the Skills CLI installs it; ``skills-lock.json`` records each source).
LIBRARY_DIRS: tuple[Path, ...] = (
    Path(__file__).resolve().parents[2] / "skills" / "deep-research" / ".agents" / "skills",
    Path(__file__).resolve().parents[2] / "skills",
)

_DESCRIPTION = (
    "Delegate a self-contained task to an agent that follows one skill (agent_type): the skill is its "
    "instructions, the skill's references are its knowledge base and its scripts are code it can run. It runs "
    "in its own context and returns a final report. Do not poll for progress or redo its work."
)
_CONTEXT_MODES = ["none", "all", "no_tools"]
#: The ``create_harness`` arguments the harness hands its own subagent (``parent_config`` in ``create_harness``).
PARENT_CONFIG_KEYS: tuple[str, ...] = (
    "model", "effort", "caching", "context_manager", "builtin_tools", "background_tasks", "builtin_plugins",
    "skills", "memory", "session", "interventions", "plugins", "hooks", "tools", "sandbox",
)


_LIBRARY_SKILLS_CACHE: dict[tuple[tuple[str, int, int], ...], list[Skill]] = {}


def _dir_fingerprint(path: Path) -> tuple[str, int, int]:
    if not path.is_dir():
        return (str(path), 0, 0)
    max_mtime = 0
    count = 0
    for entry in path.rglob("*"):
        if entry.is_file():
            count += 1
            try:
                mtime = entry.stat().st_mtime_ns
            except OSError:
                continue
            if mtime > max_mtime:
                max_mtime = mtime
    return (str(path), max_mtime, count)


def library_skills() -> list[Skill]:
    """Every skill in Ren's library folders, cached by ``(dir_path, max_mtime_ns, file_count)``."""
    key = tuple(_dir_fingerprint(path) for path in LIBRARY_DIRS)
    cached = _LIBRARY_SKILLS_CACHE.get(key)
    if cached is not None:
        return list(cached)
    skills = [skill for path in LIBRARY_DIRS if path.is_dir() for skill in Skill.from_directory(path)]
    _LIBRARY_SKILLS_CACHE.clear()
    _LIBRARY_SKILLS_CACHE[key] = skills
    return list(skills)


def knowledge_base(skill: Skill) -> FileMemoryStore | None:
    """The skill's ``references/`` folder as a read-only Strands memory store, or ``None`` when it has none."""
    if skill.path is None or not (skill.path / "references").is_dir():
        return None
    return FileMemoryStore(
        name=f"{skill.name}-references",
        description=f"The {skill.name} skill's reference documents.",
        writable=False,
        storage=LocalFileStorage(str(skill.path)).namespace("references"),
    )


def build_use_skill(
    build_agent: Callable[..., Agent],
    parent_config: dict[str, Any],
    skills: Iterable[Skill],  # use_skill: the skills, one preset each
    *,
    max_depth: int = defaults.DEFAULT_SUBAGENT_MAX_DEPTH,
) -> AgentTool | None:
    """The ``use_skill`` tool: ``build_default_subagent`` with one preset per skill; ``None`` with no skill.

    ``parent_config`` is what the caller passes ``create_harness`` (``builtin_tools`` as a mapping). The child is
    rebuilt through ``build_agent`` from it, so it keeps the caller's built-in and consumer tools (narrowable), MCP
    clients, plugins (skills), hooks and interventions; ``use_skill`` itself is in its tools.
    """
    by_name = {skill.name: skill for skill in skills}  # use_skill
    if not by_name:  # use_skill
        return None
    parent_tools: list[Any] = list(parent_config.get("tools") or [])
    # Only named tools can join the selectable set; the SDK also accepts unnamed forms (lists, dicts).
    consumer_by_name: dict[str, AgentTool] = {t.tool_name: t for t in parent_tools if isinstance(t, AgentTool)}
    mcp_clients = [t for t in parent_tools if isinstance(t, MCPClient)]
    parent_builtin: dict[str, Any] = dict(parent_config["builtin_tools"])

    def builder(spec: AgentSpec) -> Agent:
        child_config = dict(parent_config)
        if isinstance(child_config.get("context_manager"), ContextManager):
            # A ContextManager instance carries per-agent state (archive, retrieval bookkeeping), so a
            # delegate must not share the parent's. Fall back to the default strategy for children.
            child_config["context_manager"] = defaults.DEFAULT_CONTEXT_MANAGER
        skill = by_name[spec.agent_type or ""]  # use_skill
        child_config["system_prompt"] = skill.instructions  # use_skill: SKILL.md is the system prompt
        if spec.tools is not None:
            # A selected built-in keeps its parent config; web_search isn't selectable (the child resolves it
            # for its own model) and carries over as-is.
            child_config["builtin_tools"] = {
                name: setting if name == "web_search" or name in spec.tools else False
                for name, setting in parent_builtin.items()
            }
            consumer = [consumer_by_name[t] for t in spec.tools if t in consumer_by_name]
            child_config["tools"] = [*consumer, *mcp_clients]
        if spec.model is not None:
            child_config["model"] = spec.model
        # use_skill: the knowledge base is the skill's references, read-only (the harness's memory policy).
        references = knowledge_base(skill)
        child_config["memory"] = {"stores": [references]} if references is not None else False
        child_config["session"] = False
        child_config["plugins"] = ensure_pacific_clock(child_config.get("plugins"))
        child_hooks = list(child_config.get("hooks") or [])
        if not any(isinstance(hook, RunBudgetHook) for hook in child_hooks):
            child_hooks.append(RunBudgetHook(max_turns=30, run_timeout=600.0))
        child_config["hooks"] = child_hooks
        return build_agent(**child_config)

    # web_search is resolved per model, not selectable; subagent stays in, bounded by the depth guard.
    builtin_names = [
        name for name, setting in parent_builtin.items() if setting is not False and name not in ("web_search", "*")
    ]
    inherited = [*builtin_names, *consumer_by_name]
    return make_subagent(
        name="use_skill",  # use_skill
        builder=builder,
        # use_skill: one role per skill, described by its SKILL.md description.
        presets={skill.name: Preset(description=skill.description) for skill in by_name.values()},
        instructions=Fixed(None),  # use_skill: the skill is the prompt
        tools=Choice(inherited, multiple=True) if inherited else Fixed([]),
        # Offer context sharing; the generalist preset defaults to "none" (isolated).
        context=Choice(_CONTEXT_MODES),
        max_depth=max_depth,
        description=_DESCRIPTION,
    )


def with_use_skill(
    build_agent: Callable[..., Agent], parent_config: Mapping[str, Any], skills: Iterable[Skill]
) -> list[Any]:
    """``parent_config``'s tools plus ``use_skill`` over ``skills``, which is in its own children's tools too."""
    config = dict(parent_config)
    tools: list[Any] = list(config.get("tools") or [])
    config["tools"] = tools
    use_skill = build_use_skill(build_agent, config, skills)
    if use_skill is not None:
        tools.append(use_skill)
    return tools


def with_use_skill_from_kwargs(
    build_agent: Callable[..., Agent], kwargs: Mapping[str, Any], skills: Iterable[Skill]
) -> list[Any]:
    """``with_use_skill`` for ``create_harness`` keyword arguments made from a portable config
    (``harness_agent_kwargs_from_config``): the keys the harness hands its subagent, with ``builtin_tools`` (a list,
    a mapping or omitted) as the mapping the harness hands it."""
    parent = {key: kwargs[key] for key in PARENT_CONFIG_KEYS if key in kwargs}
    builtin = kwargs.get("builtin_tools")
    if builtin is None:
        parent["builtin_tools"] = {name: name in defaults.DEFAULT_BUILTIN_TOOLS for name in defaults.BUILTIN_TOOL_NAMES}
    elif not isinstance(builtin, Mapping):
        parent["builtin_tools"] = {"*": False, **{str(name): True for name in builtin}}
    return with_use_skill(build_agent, {**parent, "memory": False, "session": False}, skills)


def for_tools(model_factory: Callable[[str], Any], tools: list[Any], skills: list[Skill]) -> AgentTool | None:
    """``use_skill`` for an agent that is not itself a harness agent (Gemini Live's ``BidiAgent``): each child is a
    harness agent with ``tools``, the skills, its own ``subagent`` and ``use_skill``, on ``model_factory("use_skill")``
    made when it runs."""
    from strands.vended_plugins.skills import AgentSkills
    from strands_harness import create_harness

    def build_agent(**config: Any) -> Agent:
        return create_harness(**{**config, "model": config.get("model") or model_factory("use_skill")})

    tools = list(tools)
    use_skill = build_use_skill(build_agent, {
        "model": None, "tools": tools, "skills": AgentSkills(skills=[*skills]),
        "plugins": ensure_pacific_clock(),
        "builtin_tools": {"*": False, "subagent": True}, "builtin_plugins": [], "caching": False,
    }, skills)
    if use_skill is not None:
        tools.append(use_skill)
    return use_skill
