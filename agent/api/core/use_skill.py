"""An Oubli agent's helpers: the harness's own ``subagent``, and the ``use_skill`` agent tool every agent carries.

A helper does one task in a conversation of its own, which Strands keeps short (``panel_agent.context_manager``), and
starts no helpers itself.

``use_skill`` is a copy of that ``subagent`` tool (``strands_harness/tools/subagent.py``, ``build_default_subagent``,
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

from strands.multiagent import AgentSpec, Choice, Fixed, Preset
from strands.storage import LocalFileStorage
from strands.tools.mcp import MCPClient
from strands.types.tools import AgentTool
from strands.vended_memory_stores.file_memory_store import FileMemoryStore
from strands.vended_plugins.skills import Skill
from strands.vended_tools.subagent import make_subagent
from strands_harness import defaults

from agent.api.core.clock import ensure_pacific_clock

if TYPE_CHECKING:
    from strands import Agent

#: Oubli's own skill library (the Skills CLI installs it; ``skills-lock.json`` records each source).
LIBRARY_DIRS: tuple[Path, ...] = (
    Path(__file__).resolve().parents[2] / "skills" / "deep-research" / ".agents" / "skills",
    Path(__file__).resolve().parents[2] / "skills",
    Path(__file__).resolve().parents[2] / "skills" / "deepgram",
)

_DESCRIPTION = (
    "Delegate a self-contained task to an agent that follows one skill (agent_type): the skill is its "
    "instructions, the skill's references are its knowledge base and its scripts are code it can run. It runs "
    "in its own context and returns a final report. Do not poll for progress or redo its work."
)
_CONTEXT_MODES = ["none", "all", "no_tools"]
#: The ``create_harness`` arguments the harness hands its own subagent (``parent_config`` in ``create_harness``).
PARENT_CONFIG_KEYS: tuple[str, ...] = (
    "model", "effort", "caching", "builtin_tools", "background_tasks", "builtin_plugins",
    "skills", "memory", "session", "interventions", "plugins", "hooks", "tools", "sandbox",
)


def library_skills() -> list[Skill]:
    """Every skill in Oubli's library folders (folders holding ``SKILL.md`` folders)."""
    return [skill for path in LIBRARY_DIRS if path.is_dir() for skill in Skill.from_directory(path)]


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
    clients, plugins (skills), hooks and interventions.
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
        return build_agent(**child_config)

    # web_search is resolved per model, not selectable.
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


def with_helpers(
    build_agent: Callable[..., Agent], parent_config: Mapping[str, Any], skills: Iterable[Skill]
) -> tuple[list[Any], dict[str, Any]]:
    """``parent_config``'s tools with the agent's helpers, ``use_skill`` over ``skills`` and, where the parent has it on,
    the harness's ``subagent``; and its ``builtin_tools`` with that ``subagent`` off, as the harness asks of an agent that
    brings its own (``create_harness``, ``builtin_tools``).

    The harness gives its ``subagent``'s children the parent's ``context_manager`` and plugins. A saved thread keeps its
    own conversation manager, so theirs would be none, and a goal set for the parent would have each of them work on
    until the whole goal is met. Both helpers get their own ``context_manager`` instead, and not the goal."""
    from strands.vended_plugins.context_offloader import ContextOffloader
    from strands.vended_plugins.goal import GoalLoop
    from strands_harness.tools.subagent import build_default_subagent

    from agent.api.core.panel_agent import context_manager

    def build_helper(**config: Any) -> Agent:
        return build_agent(**config, context_manager=context_manager(config["model"]))

    builtin: dict[str, Any] = {**parent_config["builtin_tools"], "subagent": False}
    tools: list[Any] = list(parent_config.get("tools") or [])
    plugins: list[Any] = list(parent_config.get("plugins") or [])
    config: dict[str, Any] = {key: value for key, value in parent_config.items() if key != "context_manager"} | {
        "builtin_tools": builtin, "tools": tools, "memory": False, "session": False,
        "plugins": [plugin for plugin in plugins if not isinstance(plugin, (ContextOffloader, GoalLoop))]}
    use_skill = build_use_skill(build_helper, config, skills)
    helpers = [] if use_skill is None else [use_skill]
    if parent_config["builtin_tools"].get("subagent"):
        helpers.append(build_default_subagent(build_helper, config, memory=False))
    return [*tools, *helpers], builtin


def with_helpers_from_kwargs(
    build_agent: Callable[..., Agent], kwargs: Mapping[str, Any], skills: Iterable[Skill]
) -> tuple[list[Any], dict[str, Any]]:
    """``with_helpers`` for ``create_harness`` keyword arguments made from a portable config
    (``harness_agent_kwargs_from_config``): the keys the harness hands its subagent, with ``builtin_tools`` (a list,
    a mapping or omitted) as a mapping of the tools that are on."""
    given: Mapping[str, Any] | list[str] | None = kwargs.get("builtin_tools", {})
    builtin: dict[str, Any] = {"*": False, **dict.fromkeys(given, True)} if isinstance(given, list) else {**(given or {})}
    if builtin.get("*", True):
        # web_search stays the harness's own default, on where the model has search.
        builtin = {**{name: True for name in defaults.DEFAULT_BUILTIN_TOOLS if name != "web_search"},
                   **{name: setting for name, setting in builtin.items() if name != "*"}}
    return with_helpers(build_agent, {
        **{key: kwargs[key] for key in PARENT_CONFIG_KEYS if key in kwargs}, "builtin_tools": builtin}, skills)


def for_tools(model_factory: Callable[[str], Any], tools: list[Any], skills: list[Skill]) -> list[AgentTool]:
    """The harness's own ``subagent`` and ``use_skill`` for an agent that is not itself a harness agent (Gemini Live's
    ``BidiAgent``): each child is a harness agent with ``tools`` and the skills, on ``model_factory("subagent")`` made
    when it runs."""
    from strands.vended_plugins.skills import AgentSkills
    from strands_harness import create_harness

    from agent.api.core.panel_agent import context_manager

    def build_agent(**config: Any) -> Agent:
        config["model"] = config["model"] or model_factory("subagent")
        config["context_manager"] = context_manager(config["model"])
        return create_harness(**config)

    helpers, _ = with_helpers(build_agent, {
        "model": None, "tools": tools, "skills": AgentSkills(skills=[*skills]), "plugins": ensure_pacific_clock(),
        "builtin_tools": {"*": False, "subagent": True}, "builtin_plugins": [], "caching": False,
    }, skills)
    return helpers[len(tools):]
