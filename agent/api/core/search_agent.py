"""Strands Harness Search Agent & Shopping Subagent for Ron Browser Search.

Built exclusively on the native ``strands_harness`` configuration system:
- Per-level portable harness configs live in ``agent/api/configs/search/{fast,low,medium,high,xhigh}.json``
  and the shopping specialist config lives in ``agent/api/configs/search/shopping.json``.
- Every config is normalized with ``define_harness_agent_config``, converted to factory arguments
  with ``harness_agent_kwargs_from_config(config, base_dir=REPO_ROOT)``, and instantiated via
  ``create_harness()``.
- The Search Agent runs every search on xAI's ``grok-4.7`` (``strands_xai.xAIModel``) with xAI's own server-side tools
  (``xai_tools``: web and image search, X search, code execution, image generation) and writes the answer. Beside
  it, each tab Oubli's own engine leaves under ``TAB_RESULTS`` results gets an agent of its own on the same model and
  tools, which returns what is missing as Strands structured output (``TABS``,
  https://strandsagents.com/docs/user-guide/sdk/agents/structured-output/index.md). The web tab's runs on Mistral 5 Nano (``WEB_MODEL``)
  and finds pages on the websites it names (``web_search.search_sites``). The web pages and news they find are saved into the engine (``web_search.save_pages``).
- On another ``RON_SEARCH_PROVIDER`` the Search Agent searches with ``web_tools()`` and answers follow-ups, and a new
  search is Exa's streamed answer (``web_search.exa_answer``), or Brave Answers (``BraveAnswersClient.stream``) while
  ``RON_BRAVE_TOOLS=1``, beside the Shopping agent.
- Reasoning effort follows the research level, mapped onto the efforts the model accepts (``resolve_search_effort``).
- The Search Agent delegates shopping and store discovery to its ``shopping`` tool
  (``strands.vended_tools.subagent.make_subagent`` with the ``"shopping"`` ``Preset``; the harness's own ``subagent``
  sits beside it, as the harness docs offer a configured delegation tool under its own name), whose
  builder calls ``create_harness()`` to find both online retailer product links and local
  brick-and-mortar store links.
- Multi-turn conversational follow-up is backed by ``create_harness(session={"id": ..., "dir": ...})``
  (``SnapshotSessionManager`` + ``ContextOffloader``).
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import threading
import time
from collections import OrderedDict
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar, Literal, TypedDict, override
from urllib.parse import quote_plus, urlsplit

from pydantic import BaseModel, Field
from strands import Agent
from strands.agent.agent_result import AgentResult
from strands.memory import MemoryManager
from strands.memory.types import MemoryStore
from strands.multiagent.spec import AgentSpec, Choice, Fixed, Preset
from strands.types.content import Message
from strands.types.tools import AgentTool, ToolResult
from strands.vended_plugins.skills import Skill
from strands.vended_tools.subagent import make_subagent
from strands_harness import (
    HARNESS_CONTRACT,
    build_system_prompt,
    create_harness,
    define_harness_agent_config,
    harness_agent_kwargs_from_config,
)

from agent.api.core import config as app_config
from agent.api.core.brave_answers_tool import answers_client
from agent.api.core.brave_search import BraveSearchError, DiscoverItem, FeedSection
from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.dreaming import MEMORY_PROTOCOL, agent_memory
from agent.api.core.panel_agent import (
    NIM_REASONING_EFFORTS_BY_MODEL, PROVIDERS, build_model, deepseek_reasoning_efforts, gemini_thinking_levels,
    mistral_reasoning_efforts,
    provider_api_key, telnyx_reasoning_efforts, xai_reasoning_efforts,
)
from agent.api.core.web_search import TAB_RESULTS, save_pages, search_sites

REPO_ROOT = app_config.REPO_ROOT
RON_SEARCH_PROVIDER = app_config.RON_SEARCH_PROVIDER
RON_SEARCH_AGENT_MODEL = app_config.RON_SEARCH_AGENT_MODEL
RON_SEARCH_SHOPPING_MODEL = app_config.RON_SEARCH_SHOPPING_MODEL
RON_SEARCH_DEFAULT_LEVEL = app_config.RON_SEARCH_DEFAULT_LEVEL
#: The Search agent's shopping helper; ``subagent`` is the harness's own.
SHOPPING_TOOL = "shopping"
RON_SEARCH_SHOPPING_DOMAINS = app_config.RON_SEARCH_SHOPPING_DOMAINS
DEFAULT_SHOPPING_DOMAINS = getattr(app_config, "_DEFAULT_SHOPPING_DOMAINS", ())

logger = logging.getLogger(__name__)

#: Search levels supported by Ron Browser Search.
SEARCH_LEVELS = ("fast", "low", "medium", "high", "xhigh")
SearchLevel = Literal["fast", "low", "medium", "high", "xhigh"]

#: Progressive reasoning effort wanted at each search level; ``resolve_search_effort`` maps it onto
#: the efforts the configured model accepts (GLM-5.3-Flash: "low", "high", "max").
LEVEL_REASONING_EFFORT: dict[SearchLevel, str] = {
    "fast": "low",
    "low": "low",
    "medium": "medium",
    "high": "high",
    "xhigh": "xhigh",
}

SEARCH_CONFIGS_DIR: Path = Path(__file__).resolve().parent.parent / "configs" / "search"
MAX_SEARCH_SESSIONS = 64
#: The search results page's agents' folders in the user's second brain (the panel's Search destination is ``search``).
SEARCH_PAGE_FOLDER = "search-page"
SHOPPING_FOLDER = "shopping"


_MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[([^\[\]\n]{2,160})\]\(\s*(https?://[^\s)]+)\s*\)")
_PRICE_RE = re.compile(r"\$\d[\d,]*(?:\.\d{2})?(?:\s*[–-]\s*\$\d[\d,]*(?:\.\d{2})?)?")
_RATING_RE = re.compile(r"(\d\.\d)\s*(?:/\s*5|\★|stars?)", re.IGNORECASE)
_PHONE_RE = re.compile(r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}")


#: ``strands_xai`` streams each server-side tool call as one text delta in this form (``xAIModel._format_chunk``).
_XAI_TOOL_RE = re.compile(r"\n\[xAI Tool: ([\w.]+)\((.*)\)\]\n", re.DOTALL)


class WebResult(BaseModel):
    kind: ClassVar[Literal["web", "article", "video", "scholarly", "entertainment"]] = "web"

    title: str
    url: str
    description: str = Field(description="One or two sentences on what the page says")

    def item(self) -> DiscoverItem:
        return self._item()

    def _item(self, **fields: Any) -> DiscoverItem:
        return DiscoverItem(kind=self.kind, id=f"{self.kind}:{self.url}", title=self.title, url=self.url,
                            source=_hostname(self.url), description=self.description, **fields)


class NewsResult(WebResult):
    kind = "article"

    published: str | None = Field(default=None, description="Publication date as the source gives it")

    @override
    def item(self) -> DiscoverItem:
        return self._item(published=self.published, age=self.published)


class ImageResult(BaseModel):
    title: str
    image_url: str
    page_url: str

    def item(self) -> DiscoverItem:
        return DiscoverItem(kind="image", id=f"image:{self.image_url}", title=self.title, url=self.page_url,
                            source=_hostname(self.page_url), thumbnail=self.image_url, image={"url": self.image_url})


class VideoResult(WebResult):
    kind = "video"

    creator: str | None = None
    duration: str | None = None
    published: str | None = Field(default=None, description="Publication date as the source gives it")

    @override
    def item(self) -> DiscoverItem:
        return self._item(published=self.published, age=self.published,
                          video={"creator": self.creator, "duration": self.duration})


class PlaceResult(BaseModel):
    name: str
    url: str
    address: str | None = None
    phone: str | None = None
    rating: float | None = None
    review_count: int | None = None
    category: str | None = None
    latitude: float | None = Field(default=None, description="Only when a source states it")
    longitude: float | None = Field(default=None, description="Only when a source states it")

    def item(self) -> DiscoverItem:
        return DiscoverItem(kind="place", id=f"place:{self.name}:{self.address}", title=self.name, url=self.url,
                            source=_hostname(self.url), description=self.category or "",
                            place={**self.model_dump(exclude={"name", "url", "category"}),
                                   "categories": [self.category] if self.category else []})


class ScholarlyResult(WebResult):
    kind = "scholarly"

    authors: list[str] = Field(default_factory=list)
    published: str | None = Field(default=None, description="Publication date or year as the source gives it")
    pdf_url: str | None = Field(default=None, description="The open PDF, only when a search returned it")

    @override
    def item(self) -> DiscoverItem:
        return self._item(published=self.published, author=", ".join(self.authors) or None,
                          work={"pdf_url": self.pdf_url})


class EntertainmentResult(WebResult):
    kind = "entertainment"

    type: str = Field(description="film, television, music, book or game")

    @override
    def item(self) -> DiscoverItem:
        return self._item(work={"type": self.type})


class WebTab(BaseModel):
    results: list[WebResult]


class NewsTab(BaseModel):
    results: list[NewsResult]


class ImagesTab(BaseModel):
    results: list[ImageResult]


class VideosTab(BaseModel):
    results: list[VideoResult]


class PlacesTab(BaseModel):
    results: list[PlaceResult]


class ScholarlyTab(BaseModel):
    results: list[ScholarlyResult]


class EntertainmentTab(BaseModel):
    results: list[EntertainmentResult]


Tab = WebTab | NewsTab | ImagesTab | VideosTab | PlacesTab | ScholarlyTab | EntertainmentTab
#: The results page's tabs, each with what the search agent returns to fill it.
TABS: dict[str, type[Tab]] = {
    "web": WebTab, "news": NewsTab, "images": ImagesTab, "videos": VideosTab, "places": PlacesTab,
    "scholarly": ScholarlyTab, "entertainment": EntertainmentTab,
}
#: The model that fills the web tab, from the websites themselves (Tim, 2026-12-24).
WEB_MODEL = "mistral-5-nano"
TAB_NAMES = frozenset(tab.__name__ for tab in TABS.values())
#: Saves of what the tabs' agents found, held until they end (docs.python.org/3/library/asyncio-task.html#asyncio.create_task).
_saving: set[asyncio.Task[None]] = set()


@dataclass(frozen=True)
class TabSearch:
    """One search a tab's agent ran, as a chain of thought step."""

    step: dict[str, Any]


def tab_prompt(kind: str, q: str, found: Sequence[DiscoverItem]) -> str:
    """Asks for what one tab is short of; ``found`` is what Oubli's own engine has for it."""
    known = "".join(f"\n- {item.url}" for item in found)
    return (f"Find at least {TAB_RESULTS - len(found)} {kind} results for the results page of this search: {q}\n\n"
            "Search as many different ways as it takes. Return, best first, only relevant results your searches returned, "
            "with their URLs as returned; return fewer, or none, when there are no more."
            + (f"\n\nThe page already has these, so leave them out:{known}" if known else ""))


def agentic(provider: str | None = None) -> bool:
    """True when the Search Agent itself runs every search with its provider's own tools (xAI)."""
    return (provider or app_config.RON_SEARCH_PROVIDER).strip().lower() == "xai"


class SearchAgentError(Exception):
    """Typed failure of one Search Agent run. ``code`` is stable for the UI."""

    def __init__(self, code: str, message: str, *, status: int | None = None):
        super().__init__(message)
        self.code = code
        self.status = status


def _hostname(url: str) -> str:
    try:
        host = urlsplit(url).hostname or ""
        return host[4:] if host.startswith("www.") else host
    except Exception:
        return ""


def search_provider_configured(provider: str | None = None) -> bool:
    """True when the configured search model provider has credentials."""
    target = (provider or app_config.RON_SEARCH_PROVIDER).strip().lower()
    if target in PROVIDERS:
        return bool(provider_api_key(target))  # type: ignore[arg-type]
    return bool(app_config.XAI_API_KEY)


def search_config_path(name: str) -> Path:
    """Path to a native Strands Harness JSON config under ``agent/api/configs/search/``."""
    clean = name.strip().lower()
    path = SEARCH_CONFIGS_DIR / f"{clean}.json"
    if not path.is_file():
        raise ValueError(f"Unknown search harness config {name!r}; expected {path}")
    return path


def load_search_harness_config(name: str) -> dict[str, Any]:
    """Load and normalize a portable Strands Harness config from ``agent/api/configs/search/{name}.json``."""
    raw = json.loads(search_config_path(name).read_text(encoding="utf-8"))
    return define_harness_agent_config(raw)


def resolve_search_effort(
    provider: str,
    model_id: str,
    level: str,
    config_effort: str | None = None,
) -> str | None:
    """Resolve the reasoning effort for ``(provider, model_id, level)``.

    Maps ``fast -> low``, ``low -> low``, ``medium -> medium``, ``high -> high``, ``xhigh -> xhigh``,
    and validates against ``panel_agent.model_efforts(provider, model_id)``.
    """
    desired = LEVEL_REASONING_EFFORT.get(level, config_effort or "medium")  # type: ignore[arg-type]
    if desired in ("auto", "off", "none", ""):
        desired = LEVEL_REASONING_EFFORT.get(level, "low")  # type: ignore[arg-type]
    supported = {
        "xai": xai_reasoning_efforts, "mistral": mistral_reasoning_efforts,
        "deepseek": deepseek_reasoning_efforts, "gemini": gemini_thinking_levels,
        "nim": lambda model: NIM_REASONING_EFFORTS_BY_MODEL.get(model, ()),
        "telnyx": lambda model: telnyx_reasoning_efforts(model) or (),
    }.get(provider, lambda model: ())(model_id)
    if not supported:
        return desired if provider not in PROVIDERS else None
    # The nearest effort the model accepts, at or above the one wanted.
    order = ("low", "medium", "high", "xhigh", "max")
    for candidate in order[order.index(desired):] if desired in order else ():
        if candidate in supported:
            return candidate
    return next((candidate for candidate in reversed(order) if candidate in supported), supported[0])


def build_harness_from_config(
    config: Mapping[str, Any],
    *,
    provider: str | None = None,
    model_id: str | None = None,
    effort_override: str | None = None,
    extra_tools: Sequence[Any] = (),
    session_override: bool | dict[str, Any] | None = None,
    instructions_suffix: str | None = None,
    memory: Sequence[MemoryStore] = (),
    skills: Sequence[Skill] = (),
    user_location: Mapping[str, str] | None = None,
) -> Agent:
    """Construct a ``strands.Agent`` from a portable Strands Harness config via ``create_harness()``.

    Follows the Strands Harness Configuration Reference:
    1. ``define_harness_agent_config`` validates and merges harness defaults.
    2. ``harness_agent_kwargs_from_config`` resolves module-referenced tools and converts camelCase
       options to ``create_harness`` snake_case keyword arguments.
    3. Models under Ron's providers (e.g. ``xai/grok-4.7``) are built via ``panel_agent.build_model``
       into native SDK model instances with ``effort="auto"`` passed to ``create_harness`` (since
       ``create_harness`` ignores ``effort`` on pre-built ``Model`` instances).
    4. ``memory`` (``dreaming.agent_memory``) is the user's second brain and the agent's journal, with
       ``MEMORY_PROTOCOL`` on its instructions; the config's own ``memory`` stays off.
    """
    merged = dict(config)
    if instructions_suffix:
        base_inst = str(merged.get("instructions") or "").rstrip()
        merged["instructions"] = f"{base_inst}\n\n{instructions_suffix.strip()}" if base_inst else instructions_suffix.strip()
    from agent.api.core.provider_clients import connected_mcp_clients
    from agent.api.core.web_tools import QUICKWIT_PROMPT, hosted_web_clients, search_in_background, web_tools

    own_tools = agentic(provider)
    if QUICKWIT_PROMPT and not own_tools:
        merged["instructions"] = f"{merged.get('instructions') or ''}{QUICKWIT_PROMPT}"
    if memory:
        merged["instructions"] = f"{merged.get('instructions') or ''}{MEMORY_PROTOCOL}"
    if session_override is not None:
        merged["session"] = session_override

    normalized = define_harness_agent_config(merged)
    kwargs = harness_agent_kwargs_from_config(normalized, base_dir=REPO_ROOT)

    cfg_provider, sep, cfg_model = str(normalized["model"]).partition("/")
    resolved_provider = (provider or (cfg_provider if sep else app_config.RON_SEARCH_PROVIDER)).strip().lower()
    raw_model = model_id or (cfg_model if sep else str(normalized["model"]))
    if "/" in raw_model:
        p_prefix, _, m_rest = raw_model.partition("/")
        if p_prefix.lower() in PROVIDERS:
            resolved_provider = p_prefix.lower()
            raw_model = m_rest

    configured_effort = effort_override or str(kwargs.pop("effort", "auto"))
    if resolved_provider in PROVIDERS:
        effort = resolve_search_effort(resolved_provider, raw_model, configured_effort, configured_effort)
        kwargs["model"] = build_model(resolved_provider, raw_model, reasoning_effort=effort, user_location=user_location,
                                      hosted_web_search=own_tools)
        kwargs["effort"] = "auto"
    else:
        kwargs["model"] = f"{resolved_provider}/{raw_model}"
        kwargs["effort"] = configured_effort

    from strands_harness.tools.programmatic_tool_caller import make_programmatic_tool_caller

    from agent.api.core.panel_tools import installed_http_request

    builtin_cfg = kwargs.get("builtin_tools")
    has_builtin_ptc = (
        (isinstance(builtin_cfg, Mapping) and bool(builtin_cfg.get("programmatic_tool_caller")))
        or (isinstance(builtin_cfg, Sequence) and not isinstance(builtin_cfg, str) and "programmatic_tool_caller" in builtin_cfg)
    )
    ptc_tools = [] if has_builtin_ptc else [make_programmatic_tool_caller()]

    existing = list(kwargs.get("tools", []))
    seen = {getattr(t, "tool_name", None) for t in existing if getattr(t, "tool_name", None)}
    searching = [] if own_tools else [*web_tools(), *connected_mcp_clients(hosted_web_clients(wait=False))]
    added = [*searching, installed_http_request(), *ptc_tools, *extra_tools]
    kwargs["tools"] = [*existing, *(t for t in added if getattr(t, "tool_name", None) not in seen)]
    kwargs["plugins"] = ensure_pacific_clock(kwargs.get("plugins"))
    kwargs.setdefault("load_tools_from_directory", False)
    kwargs.setdefault("sort_tools", True)

    if memory:
        kwargs["memory"] = MemoryManager(stores=list(memory), injection=False)
    # 5. ``skills`` are offered through the use_skill agent tool (core/use_skill.py), a copy of the harness subagent.
    from agent.api.core.use_skill import with_use_skill_from_kwargs
    kwargs["tools"] = with_use_skill_from_kwargs(create_harness, kwargs, skills)
    kwargs["background_tasks"] = search_in_background(kwargs.get("background_tasks"))
    return create_harness(callback_handler=None, **kwargs)


def _user_location(location: Any | None, country: str) -> dict[str, str] | None:
    """The user's home place, as the search request carries it, for xAI's web search ``user_location``."""
    place = location.get("location") if isinstance(location, Mapping) else getattr(location, "location", None)
    return {"country": country, "city": place} if place else None


def _location_context_note(location: Any | None, country: str = "US") -> str:
    """Format optional geographic context for local brick-and-mortar store discovery."""
    parts: list[str] = []
    if location is not None:
        loc_str = getattr(location, "location", None) if not isinstance(location, Mapping) else location.get("location")
        lat = getattr(location, "latitude", None) if not isinstance(location, Mapping) else location.get("latitude")
        lon = getattr(location, "longitude", None) if not isinstance(location, Mapping) else location.get("longitude")
        if loc_str:
            parts.append(f"User location: {loc_str}")
        if lat is not None and lon is not None:
            parts.append(f"Coordinates: ({lat}, {lon})")
    if country:
        parts.append(f"Country: {country}")
    if not parts:
        return ""
    return (
        "## User Geographic Context\n"
        + " | ".join(parts)
        + "\nUse this location for anything nearby, such as places and brick-and-mortar stores."
    )


def build_shopping_harness(
    spec: AgentSpec | None = None,
    *,
    provider: str | None = None,
    model_id: str | None = None,
    location: Any | None = None,
    country: str = "US",
    memory: Sequence[MemoryStore] = (),
    skills: Sequence[Skill] = (),
) -> Agent:
    """Build the Shopping Specialist via ``create_harness()`` from ``shopping.json``. On its own it has its own
    folder (``shopping``); as the Search agent's subagent it gets its parent's ``memory``."""
    config = load_search_harness_config("shopping")
    if spec is not None and spec.instructions:
        config["instructions"] = spec.instructions
    loc_note = _location_context_note(location, country)
    return build_harness_from_config(
        config,
        provider=provider or app_config.RON_SEARCH_PROVIDER,
        model_id=model_id or app_config.RON_SEARCH_SHOPPING_MODEL,
        effort_override=str(config.get("effort") or "medium"),
        session_override=False,
        instructions_suffix=loc_note or None,
        memory=memory,
        skills=skills,
        user_location=_user_location(location, country),
    )


def build_shopping_subagent_tool(
    *,
    provider: str | None = None,
    model_id: str | None = None,
    location: Any | None = None,
    country: str = "US",
    builder_override: Callable[[AgentSpec], Agent] | None = None,
    on_invoked: Callable[[], None] | None = None,
    memory: Sequence[MemoryStore] = (),
    skills: Sequence[Skill] = (),
) -> AgentTool:
    """Build the ``shopping`` tool (``make_subagent``) backed by ``create_harness()``."""
    shopping_cfg = load_search_harness_config("shopping")
    instructions = str(shopping_cfg["instructions"])
    description = str(shopping_cfg["description"])

    def _builder(spec: AgentSpec) -> Agent:
        if on_invoked is not None:
            on_invoked()
        if builder_override is not None:
            return builder_override(spec)
        return build_shopping_harness(
            spec,
            provider=provider,
            model_id=model_id,
            location=location,
            country=country,
            memory=memory,
            skills=skills,
        )

    return make_subagent(
        name=SHOPPING_TOOL,
        builder=_builder,
        presets={
            "shopping": Preset(
                instructions=instructions,
                description=description,
            )
        },
        default_preset="shopping",
        instructions=Fixed(instructions),
        tools=Fixed(None),
        model=Fixed(None),
        context=Choice(["none", "no_tools"]),
    )


def create_search_agent(
    level: SearchLevel = "medium",
    *,
    user_id: str = "default",
    session_id: str | None = None,
    session_dir: Path | str | None = None,
    provider: str | None = None,
    model_id: str | None = None,
    shopping_model_id: str | None = None,
    location: Any | None = None,
    country: str = "US",
    shopping_builder: Callable[[AgentSpec], Agent] | None = None,
    on_shopping_invoked: Callable[[], None] | None = None,
) -> Agent:
    """Build a level-configured Search Agent via ``create_harness()`` from ``configs/search/{level}.json``."""
    if level not in SEARCH_LEVELS:
        raise ValueError(f"Unknown search level {level!r}; expected one of {SEARCH_LEVELS}")
    config = load_search_harness_config(level)
    memory = agent_memory(user_id, SEARCH_PAGE_FOLDER)
    from agent.api.core.teaching import agent_skills
    skills = agent_skills(user_id, SEARCH_PAGE_FOLDER)
    resolved_provider = (provider or app_config.RON_SEARCH_PROVIDER).strip().lower()
    resolved_model_id = model_id or app_config.RON_SEARCH_AGENT_MODEL
    effort = resolve_search_effort(resolved_provider, resolved_model_id, level, str(config.get("effort") or "low"))

    shopping_tool = build_shopping_subagent_tool(
        provider=resolved_provider,
        model_id=shopping_model_id or app_config.RON_SEARCH_SHOPPING_MODEL,
        location=location,
        country=country,
        builder_override=shopping_builder,
        on_invoked=on_shopping_invoked,
        memory=memory,
        skills=skills,
    )

    session_opt: bool | dict[str, Any] = (
        {"id": session_id, "dir": str(session_dir or app_config.SEARCH_SESSIONS_DIR)}
        if session_id
        else False
    )
    loc_note = _location_context_note(location, country)
    from agent.api.core.deep_research_tools import DEEP_RESEARCH_DIRECTIVE, deep_research_tools

    suffix_parts = [part for part in (loc_note, DEEP_RESEARCH_DIRECTIVE.strip()) if part]
    return build_harness_from_config(
        config,
        provider=resolved_provider,
        model_id=resolved_model_id,
        effort_override=effort,
        extra_tools=[shopping_tool, *deep_research_tools(user_id=user_id)],
        session_override=session_opt,
        instructions_suffix="\n\n".join(suffix_parts) if suffix_parts else None,
        memory=memory,
        skills=skills,
        user_location=_user_location(location, country),
    )


class _SearchSessionEntry:
    __slots__ = ("agent", "level", "updated_at", "shopping_invoked")

    def __init__(self, agent: Agent, level: SearchLevel) -> None:
        self.agent = agent
        self.level = level
        self.updated_at = time.monotonic()
        self.shopping_invoked = False


_SEARCH_SESSIONS: OrderedDict[str, _SearchSessionEntry] = OrderedDict()
#: The answered turn of each session (question + answer), which the Search Agent starts from
#: when the user asks a follow-up.
_ANSWER_TURNS: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()


def clear_search_sessions() -> None:
    """Clear in-memory search sessions (used by tests)."""
    _SEARCH_SESSIONS.clear()
    _ANSWER_TURNS.clear()


def get_search_session(session_id: str) -> Agent | None:
    """Return an existing in-memory Search Agent for ``session_id`` if present."""
    entry = _SEARCH_SESSIONS.get(session_id)
    if entry is not None:
        _SEARCH_SESSIONS.move_to_end(session_id)
        entry.updated_at = time.monotonic()
        return entry.agent
    return None


def get_or_create_search_session(
    session_id: str,
    level: SearchLevel = "medium",
    *,
    user_id: str = "default",
    provider: str | None = None,
    model_id: str | None = None,
    shopping_model_id: str | None = None,
    location: Any | None = None,
    country: str = "US",
    shopping_builder: Callable[[AgentSpec], Agent] | None = None,
) -> tuple[Agent, _SearchSessionEntry]:
    """Retrieve or construct a stateful Search Agent session for multi-turn conversation."""
    resolved_provider = (provider or app_config.RON_SEARCH_PROVIDER).strip().lower()
    resolved_model_id = model_id or app_config.RON_SEARCH_AGENT_MODEL

    existing = _SEARCH_SESSIONS.get(session_id)
    if existing is not None:
        _SEARCH_SESSIONS.move_to_end(session_id)
        existing.updated_at = time.monotonic()
        existing.shopping_invoked = False
        if existing.level != level:
            cfg = load_search_harness_config(level)
            effort = resolve_search_effort(resolved_provider, resolved_model_id, level, str(cfg.get("effort") or "low"))
            if resolved_provider in PROVIDERS:
                existing.agent.model = build_model(resolved_provider, resolved_model_id, reasoning_effort=effort,
                                                   user_location=_user_location(location, country),
                                                   hosted_web_search=agentic(resolved_provider))
            from agent.api.core.deep_research_tools import DEEP_RESEARCH_DIRECTIVE

            loc_note = _location_context_note(location, country)
            instructions = str(cfg.get("instructions") or "")
            for extra_note in (loc_note, DEEP_RESEARCH_DIRECTIVE.strip()):
                if extra_note:
                    instructions = f"{instructions}\n\n{extra_note}"
            existing.agent.system_prompt = build_system_prompt(instructions)
            existing.level = level
        return existing.agent, existing

    holder: dict[str, _SearchSessionEntry] = {}

    def _mark_shopping() -> None:
        if "entry" in holder:
            holder["entry"].shopping_invoked = True

    agent = create_search_agent(
        level,
        user_id=user_id,
        session_id=session_id,
        provider=resolved_provider,
        model_id=resolved_model_id,
        shopping_model_id=shopping_model_id,
        location=location,
        country=country,
        shopping_builder=shopping_builder,
        on_shopping_invoked=_mark_shopping,
    )
    entry = _SearchSessionEntry(agent, level)
    holder["entry"] = entry
    _SEARCH_SESSIONS[session_id] = entry
    while len(_SEARCH_SESSIONS) > MAX_SEARCH_SESSIONS:
        _SEARCH_SESSIONS.popitem(last=False)
    return agent, entry


# --- Event & Tool Output Normalization ---------------------------------------


def _normalize_image(raw: dict[str, Any]) -> dict[str, Any]:
    """One image_search_results or brave_image_search entry -> stable renderer shape."""
    img_nested = raw.get("image") if isinstance(raw.get("image"), dict) else {}
    return {
        "url": (
            raw.get("url")
            or raw.get("image_url")
            or img_nested.get("url")
            or raw.get("src")
            or raw.get("thumbnail")
            or ""
        ),
        "page_url": raw.get("page_url") or raw.get("origin_url") or raw.get("source") or raw.get("url") or "",
        "title": raw.get("title") or "",
        "width": raw.get("width") if raw.get("width") is not None else img_nested.get("width"),
        "height": raw.get("height") if raw.get("height") is not None else img_nested.get("height"),
    }


def _normalize_source_item(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Convert a Brave or xAI search result dict into the ``AgentSearchResult`` contract."""
    kind = raw.get("kind")
    place = raw.get("place") if isinstance(raw.get("place"), dict) else None
    title = str(raw.get("title") or "").strip()
    url = str(raw.get("url") or "").strip()

    if kind == "place" or place is not None:
        place_data = place or {}
        address = place_data.get("address") or raw.get("address")
        if not url and (title or address):
            query_str = ", ".join(p for p in (title, address) if p)
            url = f"https://www.google.com/maps/search/?api=1&query={quote_plus(query_str)}"
        if not url:
            return None
        hours_raw = place_data.get("hours_today") or raw.get("hours")
        hours = (
            ", ".join(str(h) for h in hours_raw if h)
            if isinstance(hours_raw, list)
            else str(hours_raw)
            if hours_raw
            else None
        )
        snippet = (
            str(raw.get("ai_description") or raw.get("description") or raw.get("snippet") or "").strip()
            or (str(address) if address else "")
        )
        return {
            "title": title or _hostname(url) or "Local Store",
            "url": url,
            "snippet": snippet,
            "source": str(raw.get("source") or _hostname(url) or "Local Store"),
            "kind": "local",
            "address": address,
            "rating": place_data.get("rating") if place_data.get("rating") is not None else raw.get("rating"),
            "review_count": place_data.get("review_count") if place_data.get("review_count") is not None else raw.get("review_count"),
            "price_range": place_data.get("price_range") or raw.get("price_range"),
            "hours": hours,
            "phone": place_data.get("phone") or raw.get("phone"),
            "distance": place_data.get("distance") if place_data.get("distance") is not None else raw.get("distance"),
        }

    if not url or not url.startswith(("http://", "https://")):
        return None
    return {
        "title": title or _hostname(url) or url,
        "url": url,
        "snippet": str(raw.get("snippet") or raw.get("description") or raw.get("abstract") or raw.get("summary") or "").strip(),
        "date": raw.get("date") or raw.get("age") or raw.get("published"),
        "source": str(raw.get("source") or _hostname(url)),
        "kind": raw.get("kind") if raw.get("kind") in ("online", "local") else "online",
    }


def extract_markdown_sources(text: str, *, default_kind: Literal["online", "local"] = "online") -> list[dict[str, Any]]:
    """Extract inline Markdown links ``[Title](https://...)`` from agent/shopping text into ``AgentSearchResult`` items."""
    if not text:
        return []
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    current_kind: Literal["online", "local"] = default_kind

    for line in text.splitlines():
        lower = line.strip().lower()
        if lower.startswith("#"):
            if any(k in lower for k in ("brick-and-mortar", "brick and mortar", "local store", "in-store", "physical store")):
                current_kind = "local"
            elif any(k in lower for k in ("online", "retailer", "product link", "e-commerce")):
                current_kind = "online"

        for match in _MARKDOWN_LINK_RE.finditer(line):
            label, url = match.group(1).strip(), match.group(2).strip()
            if not url or url in seen:
                continue
            seen.add(url)
            price_match = _PRICE_RE.search(line)
            rating_match = _RATING_RE.search(line)
            phone_match = _PHONE_RE.search(line)
            cleaned_line = _MARKDOWN_LINK_RE.sub(r"\1", line).strip().lstrip("-*•0123456789. ").strip()
            entry: dict[str, Any] = {
                "title": label or _hostname(url) or url,
                "url": url,
                "snippet": cleaned_line,
                "source": _hostname(url),
                "kind": current_kind,
            }
            if price_match:
                entry["price_range"] = price_match.group(0)
            if rating_match:
                try:
                    entry["rating"] = float(rating_match.group(1))
                except ValueError:
                    pass
            if phone_match:
                entry["phone"] = phone_match.group(0)
            results.append(entry)
    return results


class QuickwitHit(TypedDict):
    _source: dict[str, Any]


class QuickwitHits(TypedDict):
    hits: list[QuickwitHit]


def _quickwit_documents(data: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The documents of a Quickwit ``search`` result (Elasticsearch's ``hits.hits[]._source``)."""
    found: QuickwitHits | None = data.get("hits")
    return [hit["_source"] for hit in found["hits"]] if isinstance(found, dict) and "hits" in found else []


def _tool_result_step(tool_result: ToolResult) -> dict[str, Any]:
    """A tool's result for the answer's chain of thought: its text and JSON, never file bytes."""
    content = [block for block in tool_result["content"] if "text" in block or "json" in block]
    return {"type": "tool_result", "id": tool_result["toolUseId"], "status": tool_result["status"], "output": content}


def _extract_tool_result_events(tool_result: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Extract normalized ``sources`` / ``images`` events from a Strands ``toolResult`` block."""
    if tool_result.get("status") == "error":
        return []
    payloads: list[dict[str, Any]] = []
    for content_block in tool_result.get("content") or []:
        if not isinstance(content_block, Mapping):
            continue
        if isinstance(content_block.get("json"), Mapping):
            payloads.append(dict(content_block["json"]))
        elif isinstance(content_block.get("text"), str):
            text = content_block["text"].strip()
            if text.startswith("{") and text.endswith("}"):
                try:
                    parsed = json.loads(text)
                    if isinstance(parsed, dict):
                        payloads.append(parsed)
                except ValueError:
                    pass

    out: list[dict[str, Any]] = []
    for data in payloads:
        raw_results = data.get("results") or _quickwit_documents(data) or ([data] if data.get("url") and data.get("title") else [])
        if not isinstance(raw_results, list) or not raw_results:
            continue
        first = raw_results[0] if isinstance(raw_results[0], Mapping) else {}
        if first.get("kind") == "image" or "image" in first:
            images = [_normalize_image(r) for r in raw_results if isinstance(r, dict)]
            valid_images = [i for i in images if i.get("url")]
            if valid_images:
                out.append({"type": "images", "results": valid_images})
            continue

        sources: list[dict[str, Any]] = []
        place_images: list[dict[str, Any]] = []
        for r in raw_results:
            if not isinstance(r, dict):
                continue
            normalized = _normalize_source_item(r)
            if normalized is not None:
                sources.append(normalized)
            place = r.get("place") if isinstance(r.get("place"), dict) else {}
            for pic in (place.get("pictures") or [])[:2]:
                if isinstance(pic, str) and pic.startswith(("http://", "https://")):
                    place_images.append({
                        "url": pic,
                        "page_url": normalized["url"] if normalized else (r.get("url") or ""),
                        "title": r.get("title") or "",
                        "width": None,
                        "height": None,
                    })
            thumb = r.get("thumbnail")
            if isinstance(thumb, str) and thumb.startswith(("http://", "https://")) and r.get("kind") == "place":
                place_images.append({
                    "url": thumb,
                    "page_url": normalized["url"] if normalized else (r.get("url") or ""),
                    "title": r.get("title") or "",
                    "width": None,
                    "height": None,
                })
        if sources:
            out.append({"type": "sources", "results": sources})
        if place_images:
            out.append({"type": "images", "results": place_images})
    return out


def normalize_strands_chunk(chunk: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Convert one Strands ``Agent.stream_async`` event chunk into normalized search events."""
    events: list[dict[str, Any]] = []

    # 1. Strands TextStreamEvent / ReasoningTextStreamEvent / CitationStreamEvent
    data_text = chunk.get("data")
    if isinstance(data_text, str) and (call := _XAI_TOOL_RE.fullmatch(data_text)):
        return [{"type": "tool_use", "id": data_text, "name": call[1], "input": call[2]}]
    if isinstance(data_text, str) and data_text:
        events.append({"type": "delta", "text": data_text})
    r_text_top = chunk.get("reasoningText")
    if isinstance(r_text_top, str) and r_text_top:
        events.append({"type": "reasoning", "text": r_text_top})
    top_citation = chunk.get("citation")
    if isinstance(top_citation, Mapping) and (url := ((top_citation.get("location") or {}).get("web") or {}).get("url")):
        events.append({"type": "citation", "url": url, "title": _hostname(url)})
    if events:
        return events

    # 2. Raw ContentBlockDelta (when streaming directly from a model without Agent wrapper)
    cbd = chunk.get("contentBlockDelta")
    if isinstance(cbd, Mapping):
        delta = cbd.get("delta")
        if isinstance(delta, Mapping):
            text = delta.get("text")
            if isinstance(text, str) and text:
                events.append({"type": "delta", "text": text})
            reasoning = delta.get("reasoningContent")
            if isinstance(reasoning, Mapping):
                r_text = reasoning.get("text")
                if isinstance(r_text, str) and r_text:
                    events.append({"type": "reasoning", "text": r_text})
            citation = delta.get("citation")
            if isinstance(citation, Mapping) and citation.get("url"):
                events.append({
                    "type": "citation",
                    "url": str(citation["url"]),
                    "title": str(citation.get("title") or _hostname(str(citation["url"]))),
                })
        return events

    # 3. Direct ToolResultEvent({"type": "tool_result", "tool_result": ...})
    if chunk.get("type") == "tool_result" and isinstance(chunk.get("tool_result"), Mapping):
        events.append(_tool_result_step(chunk["tool_result"]))
        events.extend(_extract_tool_result_events(chunk["tool_result"]))
        return events

    # 4. Message added event carrying the model's toolUse blocks, or their toolResult blocks
    message: Message | None = chunk.get("message")
    for block in message["content"] if message else []:
        if "toolUse" in block and block["toolUse"]["name"] not in TAB_NAMES:
            use = block["toolUse"]
            events.append({"type": "tool_use", "id": use["toolUseId"], "name": use["name"], "input": use["input"]})
        if "toolResult" in block:
            events.append(_tool_result_step(block["toolResult"]))
            events.extend(_extract_tool_result_events(block["toolResult"]))
    return events


async def stream_search_session(
    q: str,
    level: SearchLevel = "medium",
    *,
    session_id: str | None = None,
    follow_up: bool = False,
    shopping: bool = True,
    country: str = "US",
    location: Any | None = None,
    provider: str | None = None,
    model_id: str | None = None,
    shopping_model_id: str | None = None,
    attachments: Sequence[Any] = (),
    user_id: str = "default",
    stored: Mapping[str, Awaitable[FeedSection]] | None = None,
) -> AsyncIterator[tuple[str, dict[str, Any]]]:
    """Run the Strands Harness Search Agent (and its ``create_harness()`` shopping subagent) and yield
    ``(sse_event_name, payload)`` pairs for ``POST /search/stream``.

    The Search agent runs the search on the query plus one block per attachment (``PromptAttachment``s), and a new search
    also fills the ``TABS`` as ``section`` events, on top of what Oubli's engine has ``stored`` for them. On a provider without its own search tools, a new search
    without attachments is the answer (Exa's, or Brave Answers) beside the Shopping agent instead."""
    resolved_provider = (provider or app_config.RON_SEARCH_PROVIDER).strip().lower()
    resolved_model_id = model_id or app_config.RON_SEARCH_AGENT_MODEL
    resolved_shopping_model = shopping_model_id or app_config.RON_SEARCH_SHOPPING_MODEL

    if not follow_up and not attachments and not agentic(resolved_provider):
        async for event in _stream_answer_and_shopping(
            q, session_id=session_id, shopping=shopping, country=country, location=location,
            provider=resolved_provider, shopping_model_id=resolved_shopping_model, user_id=user_id,
        ):
            yield event
        return

    if not search_provider_configured(resolved_provider):
        raise SearchAgentError(
            "not_configured",
            f"The {resolved_provider} API key is not set",
            status=503,
        )

    agent, entry = get_or_create_search_session(
        session_id or "ephemeral",
        level,
        user_id=user_id,
        provider=resolved_provider,
        model_id=resolved_model_id,
        shopping_model_id=resolved_shopping_model,
        location=location,
        country=country,
    )
    entry.shopping_invoked = False
    answered = _ANSWER_TURNS.pop(session_id or "ephemeral", None)
    if answered and not agent.messages:
        agent.messages.extend(answered)

    agent_text_parts: list[str] = []
    shopping_text_parts: list[str] = []
    shopping_streamed_any = False
    results: list[AgentResult] = []
    tab_results: list[AgentResult] = []
    # The tabs' searches, steps of the answer's chain of thought once it is written.
    held: list[dict[str, Any]] = []
    calls = 0
    spoken: dict[str, int] = {}

    from agent.api.core.prompt_attachments import message_content

    prompt = message_content(q, list(attachments))
    loop = asyncio.get_running_loop()
    loop_thread = threading.get_ident()
    event_queue: asyncio.Queue[Mapping[str, Any] | FeedSection | TabSearch | BaseException | None] = asyncio.Queue()
    has_callback = hasattr(agent, "callback_handler")
    previous_callback = getattr(agent, "callback_handler", None)

    def _on_background_callback(**cb_event: Any) -> None:
        if callable(previous_callback):
            previous_callback(**cb_event)
        stream = cb_event.get("tool_stream_event")
        if not isinstance(stream, Mapping):
            return
        tool_use = stream.get("tool_use")
        tool_use_id = tool_use.get("toolUseId") if isinstance(tool_use, Mapping) else None
        state = getattr(agent, "state", None)
        tasks = state.get("strands.background_tasks") if state is not None and hasattr(state, "get") else None
        if (
            not tool_use_id
            or not isinstance(tasks, list)
            or not any(isinstance(t, Mapping) and t.get("tool_use_id") == tool_use_id for t in tasks)
        ):
            return
        if threading.get_ident() == loop_thread:
            event_queue.put_nowait(cb_event)
        else:
            loop.call_soon_threadsafe(event_queue.put_nowait, cb_event)

    async def _fill_tab(kind: str) -> None:
        found = (await stored[kind]).items if stored and kind in stored else []
        if len(found) >= TAB_RESULTS:
            return
        filled: BaseModel | None = None
        try:
            tab_agent = Agent(
                model=build_model("mistral", WEB_MODEL) if kind == "web" else build_model(
                    "xai", resolved_model_id, user_location=_user_location(location, country),
                    reasoning_effort=resolve_search_effort(resolved_provider, resolved_model_id, level),
                    hosted_web_search=True),
                tools=[search_sites] if kind == "web" else [],
                system_prompt=_location_context_note(location, country), plugins=ensure_pacific_clock(),
                callback_handler=None, load_tools_from_directory=False,
            )
            async for event in tab_agent.stream_async(message_content(tab_prompt(kind, q, found), list(attachments)),
                                                      structured_output_model=TABS[kind]):
                for step in normalize_strands_chunk(event):
                    if step["type"] == "tool_use":
                        await event_queue.put(TabSearch(step))
                if "result" in event:
                    tab_results.append(event["result"])
                    filled = event["result"].structured_output
            if not isinstance(filled, Tab):
                raise TypeError(f"The search agent returned no {kind} results")
        except Exception as exc:
            logger.warning("tab=<%s>, error=<%s> | tab search failed", kind, exc)
            if not found:
                await event_queue.put(FeedSection(kind=kind, q=q, status="error", items=[], error={
                    "code": "upstream", "message": str(exc) or type(exc).__name__, "status": 502}))
            return
        known = {item.id for item in found}
        new = list({item.id: item for item in (result.item() for result in filled.results) if item.id not in known}.values())
        # The latest news before the engine's older stories; elsewhere the engine's results come first.
        items = [*new, *found] if kind == "news" else [*found, *new]
        await event_queue.put(FeedSection(kind=kind, q=q, status="ok", items=items))
        if kind in ("web", "news"):
            saving = asyncio.create_task(save_pages(new, news=kind == "news"))
            _saving.add(saving)
            saving.add_done_callback(_saving.discard)

    async def _drive_stream() -> None:
        try:
            async with asyncio.TaskGroup() as tabs:
                if agentic(resolved_provider) and not follow_up:
                    for kind in TABS:
                        _ = tabs.create_task(_fill_tab(kind))
                async for item in agent.stream_async(prompt):
                    await event_queue.put(item)
        except* Exception as group:
            await event_queue.put(group.exceptions[0])
        finally:
            await event_queue.put(None)

    if has_callback:
        agent.callback_handler = _on_background_callback
    driver = asyncio.create_task(_drive_stream())
    try:
        while True:
            queued = await event_queue.get()
            if queued is None:
                break
            if isinstance(queued, BaseException):
                raise queued
            if isinstance(queued, FeedSection):
                yield "section", queued.model_dump()
                continue
            if isinstance(queued, TabSearch):
                if results:
                    yield "agent.tool_use", queued.step
                else:
                    held.append(queued.step)
                continue
            raw_event = queued

            # Tap intermediate events from the `shopping` tool (`ToolStreamEvent`) into the `shopping.*` lane!
            tool_stream = raw_event.get("tool_stream_event")
            if isinstance(tool_stream, Mapping):
                tool_use = tool_stream.get("tool_use") or {}
                tool_name = tool_use.get("name") if isinstance(tool_use, Mapping) else None
                inner = tool_stream.get("data")
                if tool_name == SHOPPING_TOOL and isinstance(inner, Mapping):
                    entry.shopping_invoked = True
                    for sub_ev in normalize_strands_chunk(inner):
                        shopping_streamed_any = True
                        ev_type = sub_ev["type"]
                        if ev_type == "delta":
                            shopping_text_parts.append(sub_ev["text"])
                        yield f"shopping.{ev_type}", {k: v for k, v in sub_ev.items() if k != "type"}
                continue

            if raw_event.get("start_event_loop"):
                calls += 1
            result: AgentResult | None = raw_event.get("result")
            if result is not None:
                results.append(result)
                for step in held:
                    yield "agent.tool_use", step
            for ev in normalize_strands_chunk(raw_event):
                ev_type = ev["type"]
                if ev_type in ("delta", "reasoning"):
                    # Each model call's text and reasoning is a paragraph of its own.
                    if ev_type in spoken and spoken[ev_type] != calls:
                        ev["text"] = f"\n\n{ev['text']}"
                    spoken[ev_type] = calls
                if ev_type == "delta":
                    agent_text_parts.append(ev["text"])
                yield f"agent.{ev_type}", {k: v for k, v in ev.items() if k != "type"}

        full_agent_text = "".join(agent_text_parts)
        md_agent_sources = extract_markdown_sources(full_agent_text, default_kind="online")
        if md_agent_sources:
            yield "agent.sources", {"results": md_agent_sources}
            for src in md_agent_sources:
                yield "agent.citation", {"url": src["url"], "title": src["title"]}

        usage = [run.metrics.agent_invocations[-1].usage for run in [*results, *tab_results]]
        yield "agent.done", {
            "model": f"{resolved_provider}/{resolved_model_id}",
            "effort": resolve_search_effort(resolved_provider, resolved_model_id, level),
            "usage": {"input_tokens": sum(run["inputTokens"] for run in usage),
                      "output_tokens": sum(run["outputTokens"] for run in usage),
                      "total_tokens": sum(run["totalTokens"] for run in usage)},
            "incomplete": False,
        }
    except SearchAgentError:
        raise
    except Exception as exc:
        logger.warning("level=<%s>, error=<%s> | search agent stream failed", level, exc)
        raise SearchAgentError("upstream", str(exc) or type(exc).__name__, status=502) from exc
    finally:
        if has_callback and previous_callback is not None:
            agent.callback_handler = previous_callback
        if not driver.done():
            driver.cancel()
            await asyncio.gather(driver, return_exceptions=True)

    # If `shopping` streamed during the parent run, finalize the shopping lane with extracted markdown links & done.
    if entry.shopping_invoked or shopping_streamed_any:
        full_shop_text = "".join(shopping_text_parts)
        md_shop_sources = extract_markdown_sources(full_shop_text, default_kind="online")
        if md_shop_sources:
            yield "shopping.sources", {"results": md_shop_sources}
            for src in md_shop_sources:
                yield "shopping.citation", {"url": src["url"], "title": src["title"]}
        yield "shopping.done", {
            "model": f"{resolved_provider}/{resolved_shopping_model}",
            "incomplete": False,
        }
        return
    # A new search with attachments has no separate Shopping lane: the agent shops only through its
    # `shopping` tool. When it did not, close the lane the results page opened for this search.
    if not follow_up and shopping:
        yield "shopping.done", {"model": None, "incomplete": False}


def _remember_answer(session_id: str | None, q: str, text: list[str]) -> None:
    """Keep the answered turn, which the Search Agent starts from on a follow-up."""
    if session_id and text:
        _ANSWER_TURNS[session_id] = [
            {"role": "user", "content": [{"text": q}]},
            {"role": "assistant", "content": [{"text": "".join(text)}]},
        ]
        while len(_ANSWER_TURNS) > MAX_SEARCH_SESSIONS:
            _ANSWER_TURNS.popitem(last=False)


async def _exa_answer_events(q: str, session_id: str | None, country: str) -> AsyncIterator[tuple[str, dict[str, Any]]]:
    """Exa's answer for ``q`` as ``agent.*`` events: text deltas, its citations, then ``agent.done``."""
    from agent.api.core.web_search import WebSearchError, exa_answer

    if not app_config.EXA_API_KEY:
        raise SearchAgentError("not_configured", "EXA_API_KEY is not set", status=503)
    text: list[str] = []
    usage: dict[str, Any] | None = None
    try:
        async for kind, payload in exa_answer(q, country):
            if kind == "text":
                text.append(payload)
                yield "agent.delta", {"text": payload}
            elif kind == "citations":
                results = [{
                    "title": c.get("title") or _hostname(str(c.get("url") or "")), "url": c.get("url"),
                    "snippet": c.get("text") or "", "source": _hostname(str(c.get("url") or "")), "kind": "online",
                } for c in payload if c.get("url")]
                for result in results:
                    yield "agent.citation", {"url": result["url"], "title": result["title"]}
                if results:
                    yield "agent.sources", {"results": results}
            elif kind == "cost":
                usage = payload
    except WebSearchError as error:
        raise SearchAgentError(error.code, str(error), status=error.status) from error
    _remember_answer(session_id, q, text)
    yield "agent.done", {"model": "exa/answer", "usage": usage, "incomplete": False}


async def _answer_events(q: str, session_id: str | None, country: str) -> AsyncIterator[tuple[str, dict[str, Any]]]:
    """Brave Answers for ``q`` as ``agent.*`` events: text deltas, its citations, then ``agent.done``."""
    client = answers_client()
    text: list[str] = []
    done: dict[str, Any] = {}
    usage: dict[str, Any] | None = None
    try:
        async for kind, payload in client.stream(q, country=country.lower()):
            if kind == "text":
                text.append(payload)
                yield "agent.delta", {"text": payload}
            elif kind == "citation":
                yield "agent.citation", {"url": payload.url, "title": _hostname(payload.url)}
                yield "agent.sources", {"results": [{
                    "title": _hostname(payload.url) or payload.url, "url": payload.url,
                    "snippet": payload.snippet or "", "source": _hostname(payload.url), "kind": "online",
                }]}
            elif kind == "usage":
                usage = payload
            elif kind == "done":
                done = payload
    except BraveSearchError as error:
        raise SearchAgentError(error.code, str(error), status=error.status) from error
    _remember_answer(session_id, q, text)
    yield "agent.done", {"model": f"brave/{done.get('model') or client.model}", "usage": usage,
                         "incomplete": done.get("finish_reason") == "length"}


async def _shopping_events(
    q: str, *, provider: str, model_id: str, location: Any | None, country: str, user_id: str = "default",
) -> AsyncIterator[tuple[str, dict[str, Any]]]:
    """The ``create_harness()`` Shopping agent for ``q`` as ``shopping.*`` events."""
    import asyncio

    from agent.api.core.teaching import agent_skills

    if not search_provider_configured(provider):
        raise SearchAgentError("not_configured", f"The {provider} API key is not set", status=503)
    shopping_agent = await asyncio.to_thread(
        build_shopping_harness,
        provider=provider, model_id=model_id, location=location, country=country,
        memory=agent_memory(user_id, SHOPPING_FOLDER), skills=agent_skills(user_id, SHOPPING_FOLDER),
    )
    text: list[str] = []
    try:
        async for raw_event in shopping_agent.stream_async(q):
            if not isinstance(raw_event, Mapping):
                continue
            for event in normalize_strands_chunk(raw_event):
                if event["type"] == "delta":
                    text.append(event["text"])
                yield f"shopping.{event['type']}", {k: v for k, v in event.items() if k != "type"}
    finally:
        if callable(cleanup := getattr(shopping_agent, "cleanup", None)):
            await asyncio.to_thread(cleanup)
    sources = extract_markdown_sources("".join(text), default_kind="online")
    if sources:
        yield "shopping.sources", {"results": sources}
        for source in sources:
            yield "shopping.citation", {"url": source["url"], "title": source["title"]}
    yield "shopping.done", {"model": f"{provider}/{model_id}", "incomplete": False}


async def _stream_answer_and_shopping(
    q: str, *, session_id: str | None, shopping: bool, country: str, location: Any | None,
    provider: str, shopping_model_id: str, user_id: str = "default",
) -> AsyncIterator[tuple[str, dict[str, Any]]]:
    """A new search: the answer (Exa's, or Brave Answers while ``RON_BRAVE_TOOLS=1``) and the Shopping agent
    run side by side; one failing lane is reported as its own ``source_error`` and never stops the other."""
    import asyncio

    queue: asyncio.Queue[tuple[str, dict[str, Any]] | None] = asyncio.Queue()

    async def pump(source: str, events: AsyncIterator[tuple[str, dict[str, Any]]]) -> None:
        try:
            async for event in events:
                await queue.put(event)
        except SearchAgentError as error:
            await queue.put(("source_error", {"source": source, "code": error.code, "message": str(error),
                                              "status": error.status}))
        except Exception as error:
            logger.warning("source=<%s>, error=<%s> | search lane failed", source, error)
            await queue.put(("source_error", {"source": source, "code": "upstream",
                                              "message": str(error) or type(error).__name__, "status": 502}))
        finally:
            await queue.put(None)

    answer = _answer_events if app_config.brave_tools_enabled() else _exa_answer_events
    lanes = [pump("agent", answer(q, session_id, country))]
    if shopping:
        lanes.append(pump("shopping", _shopping_events(q, provider=provider, model_id=shopping_model_id,
                                                       location=location, country=country, user_id=user_id)))
    tasks = [asyncio.create_task(lane) for lane in lanes]
    try:
        remaining = len(tasks)
        while remaining:
            item = await queue.get()
            if item is None:
                remaining -= 1
            else:
                yield item
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


# --- Legacy Wire-Format Compatibility Helpers --------------------------------

AGENT_INSTRUCTIONS = (
    "You are the answer engine of the Oubli web browser. Answer the query directly and "
    "completely, with inline citations for every sourced claim."
)

SHOPPING_INSTRUCTIONS = (
    "You are the shopping assistant of the Oubli web browser. Find concrete, buyable products "
    "across both online retailers and local brick-and-mortar stores."
)


def build_agent_request(q: str, level: str, *, model: str | None = None) -> dict[str, Any]:
    """Build a search agent request descriptor for ``level`` using the native harness config."""
    resolved_level: SearchLevel = level if level in SEARCH_LEVELS else "medium"  # type: ignore[assignment]
    cfg = load_search_harness_config(resolved_level)
    resolved_model = model or app_config.RON_SEARCH_AGENT_MODEL
    effort = resolve_search_effort(app_config.RON_SEARCH_PROVIDER, resolved_model, resolved_level, str(cfg.get("effort") or "low"))
    return {
        "model": resolved_model,
        "provider": app_config.RON_SEARCH_PROVIDER,
        "preset": resolved_level,
        "level": resolved_level,
        "effort": effort,
        "input": q,
        "instructions": cfg["instructions"],
        "harness_config": cfg,
        "stream": True,
    }


def build_shopping_request(
    q: str,
    *,
    model: str | None = None,
    domains: list[str] | None = None,
) -> dict[str, Any]:
    """Build a shopping subagent request descriptor using ``configs/search/shopping.json``."""
    cfg = load_search_harness_config("shopping")
    resolved_model = model or app_config.RON_SEARCH_SHOPPING_MODEL
    domain_list = list(domains if domains is not None else app_config.RON_SEARCH_SHOPPING_DOMAINS)
    return {
        "model": resolved_model,
        "provider": app_config.RON_SEARCH_PROVIDER,
        "effort": cfg.get("effort", "medium"),
        "input": q,
        "instructions": cfg["instructions"],
        "harness_config": cfg,
        "domains": domain_list,
        "stream": True,
    }


async def stream_agent(request: dict[str, Any]) -> AsyncIterator[dict[str, Any]]:
    """Stream normalized events from the Strands Harness Search / Shopping Agent."""
    q = str(request.get("input") or request.get("q") or "")
    level: SearchLevel = request.get("preset") or request.get("level") or "medium"  # type: ignore[assignment]
    is_shopping = "preset" not in request and "level" not in request
    if is_shopping:
        import asyncio

        if not search_provider_configured():
            raise SearchAgentError("not_configured", "Search model provider API key is not set", status=503)
        shop_agent = await asyncio.to_thread(
            build_shopping_harness,
            model_id=str(request.get("model") or app_config.RON_SEARCH_SHOPPING_MODEL),
        )
        text_parts: list[str] = []
        try:
            async for raw_ev in shop_agent.stream_async(q):
                if not isinstance(raw_ev, Mapping):
                    continue
                for ev in normalize_strands_chunk(raw_ev):
                    if ev["type"] == "delta":
                        text_parts.append(ev["text"])
                    yield ev
        finally:
            if callable(cleanup := getattr(shop_agent, "cleanup", None)):
                await asyncio.to_thread(cleanup)
        md_sources = extract_markdown_sources("".join(text_parts), default_kind="online")
        if md_sources:
            yield {"type": "sources", "results": md_sources}
        yield {"type": "done", "usage": None, "model": request.get("model") or app_config.RON_SEARCH_SHOPPING_MODEL, "incomplete": False}
        return

    async for ev_name, payload in stream_search_session(
        q,
        level if level in SEARCH_LEVELS else "medium",
        shopping=False,
        model_id=str(request.get("model") or app_config.RON_SEARCH_AGENT_MODEL),
    ):
        if ev_name.startswith("agent."):
            yield {"type": ev_name.removeprefix("agent."), **payload}
