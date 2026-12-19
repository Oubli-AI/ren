"""Agent Panel construction via strands_harness ``create_harness``.

The provider config file names the agent; its prompt and string tools are not
used. Explicit provider instances, native managers/plugins and the managed
async tool catalog are passed straight through to the harness.

Composition configuration (read at construction):
* options: context=auto|agentic|sliding, tool_execution=concurrent|sequential,
  checkpointing=False, background=True, goal="". ``auto`` is ``ContextOffloader``
  plus ``SummarizingConversationManager`` (a fresh summarizer ``Agent`` on the
  panel model; the summary is written back into this thread's session).
  ``agentic`` is the native context-manager tools. ``sliding`` trims with
  ``SlidingWindowConversationManager`` and still offloads oversized tool results.
* AgentSkills carries Oubli's skill library, PANEL_SKILLS_DIR(S) and the agent's taught
  skills; use_skill (core/use_skill.py) runs any of them as its own harness agent.
  PANEL_SKILL_TOOLS is a JSON object mapping configured skill names to explicit
  tool-name arrays (including [] for no tools) for run_skill.
* PANEL_FORMATIONS_FILE is a JSON array of recursive specs. Each spec has name
  and type=agent|graph|swarm. Agents require system_prompt and tools (names).
  Graphs require nodes (node-id -> spec), edges ([[source,target],...]) and
  entry_points; swarms require children (agent specs). Optional native limits:
  execution_timeout, node_timeout, max_node_executions (graph), max_iterations
  and max_handoffs (swarm). The file replaces default formations, not think/review.
  MCP assignments use exact-name provider views that own a shared client consumer.
  Assignments must already be registered at construction; discovery is not a grant.
* root mcp.json supplies application-approved servers for on-demand activation.
  The browser's stdio factory installs accept_browser_elicitation before startup;
  other servers use native load_servers. Browser command/args/env/cwd support
  ${VAR} and ${env:VAR} references, failing on missing variables.

GoalLoop uses a separate judge model, no attempt/time cutoff and
preserve_context=True. SDK 1.56 checks optional budgets between validations, not as a
hard request deadline; it also validates pauses. The runtime's order-200 hook
prevents goal feedback from resuming a pause. Standalone construction installs
the same final-result gate, but does not provide the runtime's durable journal.

Docs:
- https://strandsagents.com/docs/user-guide/concepts/experimental/agent-config/index.md
- https://strandsagents.com/docs/user-guide/concepts/model-providers/openai-responses/index.md
- https://strandsagents.com/docs/user-guide/concepts/model-providers/mistral/index.md
- https://strandsagents.com/docs/user-guide/concepts/model-providers/google/index.md
- https://strandsagents.com/docs/integrations/model-providers/xai/index.md
"""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import logging
import os
import time

from pathlib import Path
from collections.abc import Sequence
from typing import Any, Literal

from strands.agent.agent import Agent
from strands_harness import create_harness
from strands.hooks import HookProvider
from strands.tools import ToolProvider
from strands.tools.mcp import MCPClient
from strands.types.tools import AgentTool, ToolContext

from agent.api.core import config as app_config
from agent.api.core.clock import ensure_pacific_clock
from agent.api.core.render_ui_tool import render_ui_directive
from agent.api.core.config import (
    DEEPSEEK_BASE_URL,
    DEEPSEEK_DEFAULT_MODEL,
    GEMINI_DEFAULT_MODEL,
    MISTRAL_DEFAULT_MODEL,
    NIM_DEFAULT_MODEL,
    NVIDIA_NIM_BASE_URL,
    TELNYX_DEFAULT_MODEL,
    TELNYX_INFERENCE_BASE_URL,
    PANEL_CONTEXT_BUDGET_TOKENS,
    PANEL_CONTEXT_COMPRESSION_THRESHOLD,
    PANEL_INTERVENTIONS,
    PANEL_TODOS,
    TELNYX_CHAT_COMPLETIONS_MODELS,
    TELNYX_MAX_OUTPUT_TOKENS,
    XAI_COLLECTION_IDS,
    XAI_DEFAULT_MODEL,
    XAI_NATIVE_TOOLS_ENABLED,
)
from agent.api.core.panel_browser import (
    BROWSERS,
    browser_client_factory,
    browser_server_config,
    default_browser,
    is_browser_tool,
    server_name,
)
from agent.api.core.dreaming import MEMORY_PROTOCOL, agent_memory
from agent.api.core.memory import MEMORY_DIRECTIVE, MemoryScope, live_memory_tools, memory_manager_config
from agent.api.core.retry_policy import TransientModelRetryStrategy, is_model_timeout
from agent.api.core.panel_storage import get_user_session_storage, thread_agent_id
from agent.api.core.tool_observation import trace_attributes
from agent.api.core.panel_tools import (
    DOCUMENT_TOOL_NAMES,
    PANEL_EXTRA_CORE_TOOL_NAMES,
    PanelToolCatalog,
    build_core_tools,
    create_tool_catalog,
)

logger = logging.getLogger(__name__)

ProviderName = Literal["telnyx", "gemini", "nim", "xai", "mistral", "deepseek", "openai", "anthropic"]
#: Order is preference: after ``DEFAULT_PROVIDER``, the first configured provider is the default (``default_selection``).
PROVIDERS: tuple[ProviderName, ...] = (
    "telnyx",
    "gemini",
    "nim",
    "xai",
    "mistral",
    "deepseek",
    "openai",
    "anthropic",
)
#: Every agent's default provider while it has a key, on its own default model (owner, 2026-11-17); every other
#: provider stays a choice.
DEFAULT_PROVIDER: ProviderName = "mistral"
PROJECT_ROOT = Path(__file__).resolve().parents[3]
#: Project tool library browsed/loaded by tool_catalog (never added to sys.path).
PROJECT_TOOLS_DIR = PROJECT_ROOT / "agent" / "tools" / "strands_tools"


from agent.api.core.deep_research_tools import (
    DEEP_RESEARCH_DIRECTIVE,
    DEEP_RESEARCH_TOOL_NAMES,
    deep_research_tools,
    is_deep_research_tool,
)

#: Learned skills + create_harness specialists + async Deep Research; appended to every panel-family prompt (text and Live).
SKILLS_AND_SPECIALISTS_DIRECTIVE = (
    "\nYou can learn workflows from the user's Teach a skill screen demonstration. "
    "Use list_learned_skills to discover this agent's saved skills, and use_skill to execute "
    "their ordered SOPs. New skills become available immediately, including in this session."
    "\nFor a recurring specialised job, build a specialist agent with create_harness (its tools, "
    "skills and MCP servers), recall saved specialists with list_harness_agents, and delegate to "
    "one with call_specialist (by agent_id)."
) + render_ui_directive() + DEEP_RESEARCH_DIRECTIVE



# Hosted (server-side) tools live on the MODEL config, never in Agent.tools.
# Every entry below is grounded in (a) the provider's official docs and (b) what
# the INSTALLED Strands adapter actually sends/handles. Env overrides are comma
# lists; an explicitly EMPTY env value disables hosted tools for that provider.
OPENAI_DEFAULT_MODEL = "gpt-4o"
ANTHROPIC_DEFAULT_MODEL = "claude-sonnet-4-5"
OPENAI_REASONING_EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh", "max")

# https://platform.openai.com/docs/guides/tools ; adapter: strands/models/openai_responses.py
# docstring L3-16 (web_search full incl. url citations; file_search/code_interpreter partial).
OPENAI_HOSTED_TOOLS = ("web_search", "file_search", "code_interpreter")
OPENAI_HOSTED_TOOLS_DEFAULT = ("web_search",)

# https://platform.claude.com/docs/en/agents-and-tools/tool-use/{web-search-tool,web-fetch-tool}
# Basic (non dynamic-filtering) versions: no allowed_callers/programmatic-tool-calling
# requirement, no beta header. Adapter: strands/models/anthropic.py `anthropic_tools`
# (appended alongside function tools, L505-509), handles server_tool_use /
# web_search_tool_result / web_fetch_tool_result blocks and pause_turn (L40-60, L979).
ANTHROPIC_HOSTED_TOOLS = {
    "web_search": {"type": "web_search_20250305", "name": "web_search"},
    "web_fetch": {"type": "web_fetch_20250910", "name": "web_fetch"},
}
ANTHROPIC_HOSTED_TOOLS_DEFAULT = ("web_search", "web_fetch")

# https://ai.google.dev/gemini-api/docs/{google-search,url-context,code-execution,tool-combination}
GEMINI_HOSTED_TOOLS = ("google_search", "url_context", "code_execution")
# Temporarily commented out due to Gemini free tier until bill can be paid:
# GEMINI_HOSTED_TOOLS_DEFAULT = GEMINI_HOSTED_TOOLS
GEMINI_HOSTED_TOOLS_DEFAULT: tuple[str, ...] = ()

NATIVE_PROVIDER_CAPABILITIES = {
    "openai": {
        "adapter": "strands.models.openai_responses.OpenAIResponsesModel",
        "hosted_tools_configurable": OPENAI_HOSTED_TOOLS,
        "hosted_tools_default": OPENAI_HOSTED_TOOLS_DEFAULT,
        "env": "OPENAI_HOSTED_TOOLS, OPENAI_VECTOR_STORE_IDS",
        "hosted_tool_support": {
            "web_search": "supported, including URL citations",
            "file_search": "partial: text only; file citation annotations omitted",
            "code_interpreter": "partial: text only; code and stdout/stderr omitted",
            "mcp": "partial adapter support; not enabled here",
            "image_generation": "unsupported by adapter",
            "computer_use_preview": "unsupported by adapter",
        },
        "stateful": False,
    },
    "anthropic": {
        "adapter": "strands.models.anthropic.AnthropicModel",
        "hosted_tools_configurable": tuple(ANTHROPIC_HOSTED_TOOLS),
        "hosted_tools_default": ANTHROPIC_HOSTED_TOOLS_DEFAULT,
        "env": "ANTHROPIC_HOSTED_TOOLS",
        "hosted_tool_support": {
            "web_search": "web_search_20250305 via anthropic_tools; result blocks + citations handled; pause_turn resumed",
            "web_fetch": "web_fetch_20250910 via anthropic_tools; result blocks handled",
            "code_execution": "adapter handles result blocks but not enabled (beta header not managed by adapter)",
        },
    },
    "gemini": {
        "adapter": "strands.models.gemini.GeminiModel",
        "hosted_tools_configurable": GEMINI_HOSTED_TOOLS,
        "hosted_tools_default": GEMINI_HOSTED_TOOLS_DEFAULT,
        "env": "GEMINI_HOSTED_TOOLS",
        "hosted_tool_support": {
            "google_search": "grounding via gemini_tools; grounding metadata not surfaced as citations",
            "url_context": "via gemini_tools",
            "code_execution": "via gemini_tools; executable_code/result parts not surfaced separately",
            "combination": "tool_config.include_server_side_tool_invocations=True required with function calling",
            "thinking": "thinking_config.include_thoughts=True -> reasoningContent deltas; thinking_level per GEMINI_THINKING_LEVELS_BY_MODEL",
        },
    },
    "xai": {
        "adapter": "strands_xai.xAIModel",
        "hosted_tools_configurable": ("web_search", "x_search", "code_execution", "image_generation", "collections_search"),
        "hosted_tools_default": ("web_search", "x_search", "code_execution", "image_generation"),
        "env": "XAI_NATIVE_TOOLS_ENABLED, XAI_COLLECTION_IDS",
        "hosted_tool_support": {
            "all": (
                "xai_tools (web_search with image search/understanding, x_search with image/video understanding, "
                "code_execution, image_generation) + include=['inline_citations', 'web_search_call_output', "
                "'x_search_call_output', 'verbose_streaming']; "
                "native strands_xai.xAIModel citations and encrypted state preservation"
            ),
        },
    },
    "telnyx": {
        "adapter": "strands OpenAIResponsesModel on https://api.telnyx.com/v2/ai/openai, stateful=False (strands OpenAIModel for TELNYX_CHAT_COMPLETIONS_MODELS); images per model_info.accepted_mime_types",
        "hosted_tools_configurable": (),
        "hosted_tools_default": (),
        "env": "TELNYX_API_KEY, TELNYX_MODEL, TELNYX_INFERENCE_BASE_URL, TELNYX_MAX_RETRIES",
        "hosted_tool_support": {
            "all": "none: the Responses endpoint documents model/input/instructions/stream/reasoning/service_tier/region/conversation, no built-in tools (https://developers.telnyx.com/api-reference/openai-chat/create-an-openai-compatible-response)",
            "reasoning": "reasoning.effort per telnyx_reasoning_efforts (catalogue supported_reasoning_efforts, else TELNYX_REASONING_EFFORTS_BY_MODEL); reasoning_summary_text deltas -> reasoningContent",
        },
        "stateful": False,
    },
    "mistral": {
        "adapter": "RonMistralModel(strands.models.mistral.MistralModel)",
        "hosted_tools_configurable": (),
        "hosted_tools_default": (),
        "env": None,
        "hosted_tool_support": {
            "all": "none: Mistral documents web_search/web_search_premium/code_interpreter as Conversations/Agents API only, not /v1/chat/completions (https://docs.mistral.ai/studio/agents/agent-tools/websearch)",
            "reasoning": "ThinkChunk -> reasoningContent natively in MistralModel; optional reasoning_effort forwarded on request",
        },
    },
    "deepseek": {
        "adapter": "strands OpenAIResponsesModel on https://api.deepseek.com, stateful=False",
        "hosted_tools_configurable": (),
        "hosted_tools_default": (),
        "env": "DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL, DEEPSEEK_MAX_RETRIES",
        "hosted_tool_support": {
            "all": "none",
            "reasoning": "reasoning.effort in ('low', 'high', 'max'); thinking stays on (none/minimal forbidden)",
        },
        "stateful": False,
    },
}


def _hosted_tool_names(env_name: str, allowed: tuple[str, ...], default: tuple[str, ...]) -> list[str]:
    """Comma list from env; unset -> default; set-but-empty -> none; unknown -> error."""
    raw = os.getenv(env_name)
    if raw is None:
        return list(default)
    names = list(dict.fromkeys(name.strip() for name in raw.split(",") if name.strip()))
    unknown = [name for name in names if name not in allowed]
    if unknown:
        raise ValueError(f"{env_name} supports only {', '.join(allowed)}; got {', '.join(unknown)}")
    return names

#: Per-model ``reasoning_effort`` support, from two agreeing sources:
#: https://docs.x.ai/docs/guides/reasoning (summary table) and the installed
#: strands_xai 0.6.1 ``xAIConfig.reasoning_effort`` docstring. Ordered lowest to
#: highest. ``xhigh`` needs xai-sdk >= 1.18 (pinned 1.19.0). On grok-4.5 xAI
#: treats ``xhigh`` as ``high``, so it is not offered there. grok-4.20-multi-agent
#: repurposes effort as agent count, and grok-build / grok-4.20-0309 snapshots
#: reject the parameter outright, so those return no efforts. Longest prefix wins.
#: ``reasoning_effort`` values documented on NVIDIA Build (build.nvidia.com) for each NIM model;
#: unlisted ids take none (``stepfun-ai/step-5-preview`` does not accept ``reasoning_effort``).
NIM_REASONING_EFFORTS_BY_MODEL: dict[str, tuple[str, ...]] = {
    "z-ai/glm-5.3-flash": ("low", "high", "max"),
    "moonshotai/kimi-k3.1-pro": ("low", "high", "max"),
    "thinkingmachines/inkling-2-mini": ("none", "minimal", "low", "medium", "high", "xhigh", "max"),
    "thinkingmachines/inkling-2-small": ("none", "minimal", "low", "medium", "high", "xhigh", "max"),
    "nvidia/nemotron-3.5-super-vl-120b-a12b": ("none", "low", "high"),
}

#: Telnyx ``reasoning.effort`` for models whose catalogue entry declares no ``supported_reasoning_efforts``
#: (the catalogue wins when it declares them: ``telnyx_reasoning_efforts``). Telnyx documents the enum
#: none|minimal|low|medium|high|xhigh|max with "unsupported values are rejected with a 400 error", but its gateway
#: accepts the whole enum for most models, even non-reasoning ones (live 2026-11-13), so acceptance proves nothing and
#: only these are listed. Lowercase keys; longest prefix wins.
#: - ``zai-org/glm-5.3`` (GLM-5.3, GLM-5.3-Flash): Telnyx's own examples send ``reasoning_effort="high"`` to
#:   GLM-5.3-Flash (https://developers.telnyx.com/docs/inference/getting-started); the model's documented values are
#:   low|high|max (``MISTRAL_REASONING_EFFORTS_BY_MODEL["zai-glm-5-3"]``); live, low/high/max spent 36/78/146
#:   reasoning tokens on one prompt.
#: - ``deepseek-ai/deepseek-v4`` (V4-Flash-0731, V4.1-Flash, V4.1-Flash-1017): the model server answers 422 for
#:   minimal/medium/xhigh on all three and accepts none/low/high/max (0/125/184/224 reasoning tokens).
TELNYX_REASONING_EFFORTS_BY_MODEL: dict[str, tuple[str, ...]] = {
    "zai-org/glm-5.3": ("low", "high", "max"),
    "deepseek-ai/deepseek-v4": ("none", "low", "high", "max"),
}
#: Catalogue tasks the chat agent can run (the listing also carries speech-to-speech models).
TELNYX_CHAT_TASKS = frozenset({"text-generation", "text-to-text"})

XAI_REASONING_EFFORTS_BY_MODEL: dict[str, tuple[str, ...]] = {
    # grok-4.7: docs "grok-4.7, grok-4.6 and grok-4.5 support reasoning_effort ...
    # xhigh is available on grok-4.6 and later"; live 2026-10-09: none -> "This model
    # does not support reasoning_effort value none", low/medium/high/xhigh accepted.
    "grok-4.7": ("low", "medium", "high", "xhigh"),
    "grok-4.6": ("low", "medium", "high", "xhigh"),
    "grok-4.5": ("low", "medium", "high"),
    "grok-4.3": ("none", "low", "medium", "high"),
    "grok-4.20-multi-agent": (),
    "grok-4.20": (),
    "grok-build": (),
}

#: Per-model Gemini ``thinking_config.thinking_level`` values on ``generateContent``.
#: Source: the "Controlling thinking" table at
#: https://ai.google.dev/gemini-api/docs/thinking plus the per-model pages for
#: the Nano Banana image models (``minimal``/``high``; Nano Banana 2.1 adds
#: ``medium``), confirmed live on 2026-10-09 with ``include_thoughts=True`` for
#: every flash id, the ``-latest`` aliases and ``gemini-robotics-er-2-preview``
#: (``MINIMAL`` is rejected with ``400 "Thinking level MINIMAL is not supported"``
#: exactly where the table omits it). TTS, transcribe and computer-use ids answer
#: ``400 "Thinking level is not supported for this model"`` and return no efforts.
#: Ordered lowest to highest. Longest prefix wins.
GEMINI_THINKING_LEVELS_BY_MODEL: dict[str, tuple[str, ...]] = {
    "gemini-4-hydrogen": ("low", "medium", "high"),
    "gemini-3.8-flash": ("low", "medium", "high"),
    "gemini-3.7-flash": ("low", "medium", "high"),
    "gemini-3.6-flash": ("minimal", "low", "medium", "high"),
    "gemini-3.5-flash-lite": ("minimal", "low", "medium", "high"),
    "gemini-3.5-flash": ("minimal", "low", "medium", "high"),
    "gemini-3.1-pro-preview": ("low", "medium", "high"),
    "gemini-3.1-flash-lite-image": ("minimal", "high"),
    "gemini-3.1-flash-lite": ("minimal", "low", "medium", "high"),
    "gemini-3.1-flash-image": ("minimal", "high"),
    "gemini-3-flash-preview": ("minimal", "low", "medium", "high"),
    "gemini-3-pro-preview": ("low", "high"),
    # Nano Banana Pro: model page says thinking is supported but documents no
    # levels, and the Interactions image guide lists only 2.1 / 3.1 Flash Image /
    # 3.1 Flash Lite Image as level-configurable.
    "gemini-3-pro-image": (),
    "gemini-nano-banana-2.1": ("minimal", "medium", "high"),
    "gemini-2.5-pro": ("low", "medium", "high"),
    "gemini-2.5-flash-lite": ("low", "medium", "high"),
    "gemini-2.5-flash-image": (),
    "gemini-2.5-flash": ("low", "medium", "high"),
    "gemini-robotics-er-2-preview": ("minimal", "low", "medium", "high"),
    # Aliases: "Latest release of Gemini Flash/Flash-Lite/Pro" (models.list). Live:
    # flash-latest rejects MINIMAL (= 3.8 Flash), flash-lite-latest accepts all
    # four (= 3.5 Flash-Lite); pro-latest follows 3.1 Pro.
    "gemini-flash-lite-latest": ("minimal", "low", "medium", "high"),
    "gemini-flash-latest": ("low", "medium", "high"),
    "gemini-pro-latest": ("low", "medium", "high"),
}

#: Gemini ids that match a family prefix above but have no thinking control
#: (speech, transcription, image-only and computer-use surfaces).
GEMINI_THINKING_LEVELS_EXCLUDED_SUFFIXES: tuple[str, ...] = (
    "-tts",
    "-tts-preview",
    "-transcribe",
)

#: Documented popular Gemini models used when live listing is unavailable.
GEMINI_FALLBACK_MODELS = (
    "gemini-4-hydrogen",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
)

#: Documented Mistral example id used when live listing is unavailable.
MISTRAL_BASE_URL = "https://api.mistral.ai/v1"
MISTRAL_FALLBACK_MODELS = ("mistral-5-flash", "mistral-5-nano")

#: Documented direct DeepSeek V4 models and reasoning efforts (thinking stays ON; none/minimal forbidden).
DEEPSEEK_FALLBACK_MODELS: tuple[str, ...] = ("deepseek-flash", "deepseek-v4-pro")
DEEPSEEK_REASONING_EFFORTS: tuple[str, ...] = ("low", "high", "max")
_DEEPSEEK_FORBIDDEN_EFFORTS = frozenset({"none", "minimal"})
_DEEPSEEK_CARDS: dict[str, dict[str, Any]] = {}

_MISTRAL_PREFIXES = (
    "mistral",
    "magistral",
    "codestral",
    "pixtral",
    "ministral",
    "devstral",
    "open-mistral",
    "open-mixtral",
)


def provider_api_key(provider: ProviderName) -> str | None:
    if provider in ("openai", "anthropic"):
        key_name = f"{provider.upper()}_API_KEY"
        return os.getenv(key_name) or getattr(app_config, key_name, None)
    return {
        "nim": app_config.NVIDIA_NIM_API_KEY,
        "mistral": app_config.MISTRAL_API_KEY,
        "deepseek": app_config.DEEPSEEK_API_KEY,
        "xai": app_config.XAI_API_KEY,
        "gemini": app_config.GEMINI_API_KEY,
        "telnyx": app_config.TELNYX_API_KEY,
    }[provider]


def provider_default_model(provider: ProviderName) -> str:
    if provider in ("openai", "anthropic"):
        fallback = OPENAI_DEFAULT_MODEL if provider == "openai" else ANTHROPIC_DEFAULT_MODEL
        return (
            os.getenv(f"{provider.upper()}_MODEL")
            or getattr(app_config, f"{provider.upper()}_DEFAULT_MODEL", None)
            or fallback
        )
    return {
        "nim": NIM_DEFAULT_MODEL,
        "mistral": MISTRAL_DEFAULT_MODEL,
        "deepseek": DEEPSEEK_DEFAULT_MODEL,
        "xai": XAI_DEFAULT_MODEL,
        "gemini": GEMINI_DEFAULT_MODEL,
        "telnyx": TELNYX_DEFAULT_MODEL,
    }[provider]


def chat_providers() -> tuple[ProviderName, ...]:
    """Providers offered to chat agents (``RON_CHAT_PROVIDERS``): the model picker, defaults and takeover runs.

    A comma list of ``PROVIDERS`` ids, kept in ``PROVIDERS`` (preference) order; unset or empty means every
    provider, an unknown id is an error. Live (``/bidi``) is not chat: it uses ``GEMINI_API_KEY`` either way.
    """
    names = {name.strip().lower() for name in os.getenv("RON_CHAT_PROVIDERS", "").split(",") if name.strip()}
    unknown = sorted(names.difference(PROVIDERS))
    if unknown:
        raise ValueError(f"RON_CHAT_PROVIDERS supports only {', '.join(PROVIDERS)}; got {', '.join(unknown)}")
    return tuple(name for name in PROVIDERS if not names or name in names)


def configured_providers() -> list[ProviderName]:
    return [name for name in chat_providers() if provider_api_key(name)]


def infer_provider(model_id: str) -> ProviderName | None:
    """Guess a provider when the client omits ``provider``."""
    if not model_id:
        selection = default_selection()
        return selection[0] if selection else None
    lowered = model_id.lower()
    if model_id in NIM_MODELS:
        return "nim"
    if lowered.startswith(("moonshotai/", "zai-org/", "poolside/", "qwen/", "deepseek-ai/")):
        return "telnyx"
    if lowered.startswith("z-ai/"):
        return "nim"
    if lowered.startswith("deepseek-"):
        return "deepseek"
    if lowered.startswith("claude-"):
        return "anthropic"
    if lowered.startswith(("gpt-", "chatgpt-", "o1", "o3", "o4")):
        return "openai"
    if lowered.startswith("gemini"):
        return "gemini"
    if lowered.startswith("grok"):
        return "xai"
    if any(lowered.startswith(prefix) for prefix in _MISTRAL_PREFIXES):
        return "mistral"
    ready = configured_providers()
    return ready[0] if ready else None


def xai_reasoning_efforts(model_id: str) -> tuple[str, ...]:
    """Documented ``reasoning_effort`` values for a Grok model id; empty if unsupported."""
    lowered = model_id.lower()
    for family in sorted(XAI_REASONING_EFFORTS_BY_MODEL, key=len, reverse=True):
        if lowered == family or lowered.startswith(family + "-"):
            return XAI_REASONING_EFFORTS_BY_MODEL[family]
    return ()


def xai_accepts_reasoning_effort(model_id: str) -> bool:
    return bool(xai_reasoning_efforts(model_id))


def _efforts_by_family(table: dict[str, tuple[str, ...]], model_id: str) -> tuple[str, ...]:
    """Longest-prefix lookup shared by the per-provider effort tables."""
    lowered = model_id.lower()
    for family in sorted(table, key=len, reverse=True):
        if lowered == family or lowered.startswith((family + "-", family + ".")):
            return table[family]
    return ()


def mistral_reasoning_efforts(model_id: str) -> tuple[str, ...]:
    """No ``reasoning.effort`` is configured for Mistral."""
    return ()


def deepseek_catalogue(*, refresh: bool = False) -> dict[str, dict[str, Any]]:
    """Direct DeepSeek ``GET /models`` entries by id via the OpenAI SDK."""
    global _DEEPSEEK_CARDS
    if _DEEPSEEK_CARDS and not refresh:
        return _DEEPSEEK_CARDS
    from openai import OpenAI

    with OpenAI(**_native_client_args("deepseek"), base_url=DEEPSEEK_BASE_URL) as client:
        cards = {item.id: item.model_dump(warnings=False) for item in client.models.list() if item.id}
    _DEEPSEEK_CARDS = cards
    return cards


def deepseek_reasoning_efforts(model_id: str) -> tuple[str, ...]:
    """Supported DeepSeek reasoning efforts: ``("low", "high", "max")`` (thinking stays ON)."""
    declared = (_DEEPSEEK_CARDS.get(model_id) or {}).get("supported_reasoning_efforts")
    if isinstance(declared, list) and declared:
        filtered = tuple(
            str(value) for value in declared
            if str(value).lower() not in _DEEPSEEK_FORBIDDEN_EFFORTS and str(value) in DEEPSEEK_REASONING_EFFORTS
        )
        if filtered:
            return filtered
    return DEEPSEEK_REASONING_EFFORTS


def gemini_thinking_levels(model_id: str) -> tuple[str, ...]:
    """Documented ``thinking_level`` values for a Gemini model id; empty if the model has no thinking control."""
    lowered = model_id.lower().removeprefix("models/")
    if lowered.endswith(GEMINI_THINKING_LEVELS_EXCLUDED_SUFFIXES) or "computer-use" in lowered:
        return ()
    return _efforts_by_family(GEMINI_THINKING_LEVELS_BY_MODEL, lowered)


#: Telnyx's last model listing by id (``telnyx_catalogue``); replaced whole on every read.
_TELNYX_CARDS: dict[str, dict[str, Any]] = {}


def telnyx_catalogue(*, refresh: bool = False) -> dict[str, dict[str, Any]]:
    """Telnyx's ``GET /v2/ai/openai/models`` entries by id, through the OpenAI SDK as Telnyx documents
    ("clients pointed at https://api.telnyx.com/v2/ai/openai can call client.models.list()",
    https://developers.telnyx.com/api-reference/openai-chat/get-available-models-openai-compatible). Each entry keeps
    Telnyx's extra fields (``task``, ``context_length``, ``is_vision_supported``, ``supported_reasoning_efforts``,
    ``service_tiers``). Kept for the process; ``refresh`` reads it again. Raises when the listing fails."""
    global _TELNYX_CARDS
    if _TELNYX_CARDS and not refresh:
        return _TELNYX_CARDS
    from openai import OpenAI

    with OpenAI(**_native_client_args("telnyx"), base_url=TELNYX_INFERENCE_BASE_URL) as client:
        # Telnyx's ``created`` is an ISO timestamp where ``openai.types.Model`` declares an int.
        cards = {item.id: item.model_dump(warnings=False) for item in client.models.list() if item.id}
    _TELNYX_CARDS = cards
    return cards


def telnyx_reasoning_efforts(model_id: str) -> tuple[str, ...] | None:
    """A Telnyx model's ``reasoning.effort`` values: its catalogue ``supported_reasoning_efforts`` when declared,
    else ``TELNYX_REASONING_EFFORTS_BY_MODEL``; ``None`` when the catalogue cannot be read now."""
    try:
        declared = (telnyx_catalogue().get(model_id) or {}).get("supported_reasoning_efforts")
    except Exception as error:  # a listing failure leaves validation to Telnyx's own 400
        logger.warning("model=<%s>, error=<%s> | telnyx model listing failed: reasoning efforts unknown", model_id, error)
        return None
    if isinstance(declared, list) and declared:
        return tuple(str(value) for value in declared)
    return _efforts_by_family(TELNYX_REASONING_EFFORTS_BY_MODEL, model_id)


def _env_integer(name: str, default: int, *, minimum: int = 0) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        raise ValueError(f"{name} must be an integer >= {minimum}.") from None
    if value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}.")
    return value


def _native_client_args(provider: ProviderName) -> dict[str, Any]:
    key = provider_api_key(provider)
    if not key:
        raise ValueError(f"{provider.upper()}_API_KEY is not configured.")
    args: dict[str, Any] = {"api_key": key}
    # Native HTTP retries are separate from Agent(retry_strategy=...). Omit the
    # option by default to retain each installed client's own retry defaults.
    retry_env = f"{provider.upper()}_MAX_RETRIES"
    if os.getenv(retry_env) is not None:
        args["max_retries"] = _env_integer(retry_env, 2)
    return args


def openai_hosted_tools(model_id: str) -> list[dict[str, Any]]:
    """OpenAI Responses built-in tools (default: web_search). OPENAI_HOSTED_TOOLS overrides.

    file_search additionally requires OPENAI_VECTOR_STORE_IDS. Hosted tools are
    model params and never entries in Agent.tools. model_id is accepted for
    symmetry; OpenAI documents web_search on current models without a fixed list.
    """
    del model_id
    tools: list[dict[str, Any]] = []
    for name in _hosted_tool_names("OPENAI_HOSTED_TOOLS", OPENAI_HOSTED_TOOLS, OPENAI_HOSTED_TOOLS_DEFAULT):
        tool: dict[str, Any] = {"type": name}
        if name == "file_search":
            ids = [value.strip() for value in os.getenv("OPENAI_VECTOR_STORE_IDS", "").split(",") if value.strip()]
            if not ids:
                raise ValueError("OPENAI_VECTOR_STORE_IDS is required for file_search.")
            tool["vector_store_ids"] = ids
        elif name == "code_interpreter":
            tool["container"] = {"type": "auto"}
        tools.append(tool)
    return tools


def anthropic_hosted_tools() -> list[dict[str, Any]]:
    """Anthropic server tools for the `anthropic_tools` adapter config (basic, non-beta versions)."""
    return [dict(ANTHROPIC_HOSTED_TOOLS[name]) for name in
            _hosted_tool_names("ANTHROPIC_HOSTED_TOOLS", tuple(ANTHROPIC_HOSTED_TOOLS), ANTHROPIC_HOSTED_TOOLS_DEFAULT)]


def gemini_hosted_tools() -> list[Any]:
    """Gemini built-in tools (disabled on free tier)."""
    return []


def _mistral_tool_id(raw_id: str, id_map: dict[str, str], used: set[str]) -> str:
    """Deterministically map any ``toolUseId`` to a Mistral-valid 9-char ASCII alphanumeric id."""
    if raw_id in id_map:
        return id_map[raw_id]
    if len(raw_id) == 9 and raw_id.isascii() and raw_id.isalnum() and raw_id not in used:
        id_map[raw_id] = raw_id
        used.add(raw_id)
        return raw_id
    attempt = 0
    while True:
        seed = raw_id if attempt == 0 else f"{raw_id}:{attempt}"
        candidate = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:9]
        if candidate not in used:
            id_map[raw_id] = candidate
            used.add(candidate)
            return candidate
        attempt += 1


def _build_ron_mistral_model(
    api_key: str,
    model_id: str,
    *,
    reasoning_effort: str | None = None,
    cache_config: Any = None,
) -> Any:
    """Construct ``RonMistralModel`` subclassing Strands' native ``MistralModel``."""
    return RonMistralModel(
        api_key=api_key,
        model_id=model_id,
        reasoning_effort=reasoning_effort,
        cache_config=cache_config,
    )


from strands.models.mistral import MistralModel as _BaseMistralModel


VALID_MISTRAL_REASONING_EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh", "max")


class RonMistralModel(_BaseMistralModel):
    """Native Strands ``MistralModel`` with deterministic 9-char tool IDs, orphan thinking cleanup, and optional ``reasoning_effort``."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        reasoning_effort: str | None = None,
        client_args: dict[str, Any] | None = None,
        **model_config: Any,
    ) -> None:
        if reasoning_effort is not None and reasoning_effort not in VALID_MISTRAL_REASONING_EFFORTS:
            raise ValueError(
                f"Invalid Mistral reasoning_effort {reasoning_effort!r}; expected one of {VALID_MISTRAL_REASONING_EFFORTS}"
            )
        self._reasoning_effort = reasoning_effort
        super().__init__(api_key=api_key, client_args=client_args, **model_config)

    def format_request(
        self,
        messages: Any,
        tool_specs: Any = None,
        system_prompt: str | None = None,
        agent_metadata: Any = None,
    ) -> dict[str, Any]:
        request = super().format_request(messages, tool_specs, system_prompt, agent_metadata)
        if self._reasoning_effort:
            request["reasoning_effort"] = self._reasoning_effort
        return request

    def _format_request_messages(self, messages: Any, system_prompt: str | None = None) -> list[dict[str, Any]]:
        id_map: dict[str, str] = {}
        used: set[str] = set()
        id_to_name: dict[str, str] = {}
        sanitized: list[dict[str, Any]] = []
        for message in messages:
            contents = message.get("content") or []
            has_payload = any(
                (isinstance(b, dict) and (
                    ("text" in b and bool(b.get("text")))
                    or "image" in b
                    or "toolUse" in b
                    or "toolResult" in b
                ))
                for b in contents
            )
            new_contents: list[dict[str, Any]] = []
            for block in contents:
                if not isinstance(block, dict):
                    continue
                if "reasoningContent" in block:
                    if not has_payload:
                        continue
                    rc = block.get("reasoningContent") or {}
                    rt = rc.get("reasoningText") if isinstance(rc, dict) else None
                    if not isinstance(rt, dict) or not rt.get("text") or rt.get("signature"):
                        continue
                    new_contents.append(block)
                elif "toolUse" in block:
                    tu = dict(block["toolUse"])
                    mapped_id = _mistral_tool_id(str(tu.get("toolUseId", "")), id_map, used)
                    tu["toolUseId"] = mapped_id
                    if isinstance(tu.get("name"), str) and tu["name"]:
                        id_to_name[mapped_id] = tu["name"]
                    new_contents.append({**block, "toolUse": tu})
                elif "toolResult" in block:
                    tr = dict(block["toolResult"])
                    tr["toolUseId"] = _mistral_tool_id(str(tr.get("toolUseId", "")), id_map, used)
                    new_contents.append({**block, "toolResult": tr})
                else:
                    new_contents.append(block)
            if new_contents:
                sanitized.append({**message, "content": new_contents})
        formatted = super()._format_request_messages(sanitized, system_prompt)
        for msg in formatted:
            if msg.get("role") == "tool" and msg.get("tool_call_id") in id_to_name:
                msg["name"] = id_to_name[msg["tool_call_id"]]
        return formatted


def build_model(
    provider: ProviderName,
    model_id: str,
    reasoning_effort: str | None = None,
    *, hosted_tools: bool = True,
    session_id: str | None = None,
) -> Any:
    """Construct the native SDK (or community) model instance for ``provider``.

    Every provider uses a process-shared pooled SDK client (``provider_clients.py``) and native
    prompt caching (``CacheConfig`` / ``conversation_id`` / automatic implicit caching) with
    zero synchronous HTTP ``/models`` probes on the hot path.
    """
    model = _provider_model(provider, model_id, reasoning_effort, hosted_tools=hosted_tools, session_id=session_id)
    from agent.api.core.context_windows import cached_context_window

    window = cached_context_window(provider, model_id)
    if window:
        model.update_config(context_window_limit=window)
    if provider != "xai" and model.model_info.capabilities.accepted_mime_types is None:
        from agent.api.core.media_capabilities import cached_accepted_mime_types
        from strands.models import ModelCapabilities, ModelInfo

        mimes = cached_accepted_mime_types(provider, model_id)
        if mimes is not None:
            model.update_config(model_info=ModelInfo(
                capabilities=ModelCapabilities(accepted_mime_types=mimes)))
    return model


def _provider_model(
    provider: ProviderName,
    model_id: str,
    reasoning_effort: str | None,
    *, hosted_tools: bool,
    session_id: str | None = None,
) -> Any:
    from strands.models.model import CacheConfig

    if provider == "nim":
        api_key = provider_api_key("nim")
        if not api_key:
            raise ValueError("NVIDIA_NIM_API_KEY is not configured.")
        from strands.models.openai import OpenAIModel

        supported = NIM_REASONING_EFFORTS_BY_MODEL.get(model_id, ())
        if reasoning_effort and reasoning_effort not in supported:
            raise ValueError(f"{model_id} does not accept reasoning_effort={reasoning_effort!r}; "
                             + (f"supported: {', '.join(supported)}" if supported else "no efforts are documented"))
        nim_config: OpenAIModel.OpenAIConfig = {"model_id": model_id}
        if reasoning_effort:
            nim_config["params"] = {"reasoning_effort": reasoning_effort}
        return OpenAIModel(
            client_args={**_native_client_args(provider), "base_url": NVIDIA_NIM_BASE_URL},
            **nim_config,
        )

    if provider == "openai":
        client_args = _native_client_args(provider)
        from strands.models.openai_responses import OpenAIResponsesModel

        openai_params: dict[str, Any] = {}
        if reasoning_effort:
            # The installed OpenAI Reasoning schema restricts this field to
            # gpt-5/o-series. Its enum is NOT a per-model capability guarantee.
            if not model_id.startswith(("gpt-5", "o1", "o3", "o4")):
                raise ValueError("OpenAI reasoning_effort requires a gpt-5 or o-series model.")
            if reasoning_effort not in OPENAI_REASONING_EFFORTS:
                raise ValueError("Invalid OpenAI reasoning_effort.")
            openai_params["reasoning"] = {"effort": reasoning_effort}
        tools = openai_hosted_tools(model_id) if hosted_tools else []
        if tools:
            openai_params["tools"] = tools
        openai_config: OpenAIResponsesModel.OpenAIResponsesConfig = {
            "model_id": model_id,
            "stateful": False,
            "cache_config": CacheConfig(),
        }
        if openai_params:
            openai_config["params"] = openai_params
        return OpenAIResponsesModel(client_args=client_args, **openai_config)

    if provider == "telnyx":
        client_args = _native_client_args(provider)
        from strands.models.openai import OpenAIModel
        from strands.models.openai_responses import OpenAIResponsesModel

        if reasoning_effort:
            supported = telnyx_reasoning_efforts(model_id)
            if supported is not None and reasoning_effort not in supported:
                raise ValueError(f"{model_id} does not accept reasoning_effort={reasoning_effort!r}; "
                                 + (f"supported: {', '.join(supported)}" if supported else "no efforts are documented"))
        telnyx_args = {**client_args, "base_url": TELNYX_INFERENCE_BASE_URL}
        if model_id in TELNYX_CHAT_COMPLETIONS_MODELS:
            chat_params: dict[str, Any] = {"max_completion_tokens": TELNYX_MAX_OUTPUT_TOKENS}
            if reasoning_effort:
                chat_params["reasoning_effort"] = reasoning_effort
            chat_config: OpenAIModel.OpenAIConfig = {
                "model_id": model_id,
                "params": chat_params,
            }
            return OpenAIModel(client_args=telnyx_args, **chat_config)
        # Telnyx keeps no response ids ("Response id parameter is not supported"): stateless, full history per call.
        responses_params: dict[str, Any] = {"max_output_tokens": TELNYX_MAX_OUTPUT_TOKENS}
        if reasoning_effort:
            responses_params["reasoning"] = {"effort": reasoning_effort}
        responses_config: OpenAIResponsesModel.OpenAIResponsesConfig = {
            "model_id": model_id,
            "stateful": False,
            "params": responses_params,
        }
        return OpenAIResponsesModel(client_args=telnyx_args, **responses_config)

    if provider == "anthropic":
        client_args = _native_client_args(provider)
        from strands.models.anthropic import AnthropicModel

        if reasoning_effort:
            raise ValueError("Anthropic reasoning_effort is not configured; do not send OpenAI effort values.")
        kwargs: dict[str, Any] = {
            "client_args": client_args,
            "model_id": model_id,
            "max_tokens": _env_integer("ANTHROPIC_MAX_TOKENS", 128000, minimum=1),
            "cache_config": CacheConfig(
                strategy="auto",
                system_prompt_ttl=True,
                tools_ttl=True,
                messages_ttl=True,
            ),
        }
        hosted = anthropic_hosted_tools() if hosted_tools else []
        if hosted:
            kwargs["anthropic_tools"] = hosted
        return AnthropicModel(**kwargs)

    if provider == "mistral":
        api_key = provider_api_key("mistral")
        if not api_key:
            raise ValueError("MISTRAL_API_KEY is not configured.")
        return _build_ron_mistral_model(
            api_key,
            model_id,
            reasoning_effort=reasoning_effort,
            cache_config=CacheConfig(),
        )

    if provider == "deepseek":
        api_key = provider_api_key("deepseek")
        if not api_key:
            raise ValueError("DEEPSEEK_API_KEY is not configured.")
        from strands.models.openai_responses import OpenAIResponsesModel

        deepseek_config: OpenAIResponsesModel.OpenAIResponsesConfig = {
            "model_id": model_id,
            "stateful": False,
            "cache_config": None,
        }
        if reasoning_effort:
            if reasoning_effort.lower() in _DEEPSEEK_FORBIDDEN_EFFORTS:
                raise ValueError(
                    f"DeepSeek reasoning_effort={reasoning_effort!r} is forbidden (thinking must remain ON); "
                    f"supported: {', '.join(DEEPSEEK_REASONING_EFFORTS)}"
                )
            supported = deepseek_reasoning_efforts(model_id)
            if reasoning_effort not in supported:
                raise ValueError(
                    f"{model_id} does not accept reasoning_effort={reasoning_effort!r}; "
                    f"supported: {', '.join(supported)}"
                )
            deepseek_config["params"] = {"reasoning": {"effort": reasoning_effort}}
        return OpenAIResponsesModel(
            client_args={**_native_client_args(provider), "base_url": DEEPSEEK_BASE_URL},
            **deepseek_config,
        )

    if provider == "xai":
        api_key = provider_api_key("xai")
        if not api_key:
            raise ValueError("XAI_API_KEY is not configured.")
        from strands_xai import xAIModel

        kwargs: dict[str, Any] = {"client_args": {"api_key": api_key}, "model_id": model_id}
        if session_id:
            kwargs["params"] = {"conversation_id": session_id}
        if hosted_tools and XAI_NATIVE_TOOLS_ENABLED:
            from xai_sdk.tools import code_execution, collections_search, image_generation, web_search, x_search

            xai_tools: list[Any] = [
                web_search(enable_image_understanding=True, enable_image_search=True),
                x_search(enable_image_understanding=True, enable_video_understanding=True),
                code_execution(),
                image_generation(),
            ]
            if XAI_COLLECTION_IDS:
                xai_tools.append(collections_search(collection_ids=XAI_COLLECTION_IDS))
            kwargs["xai_tools"] = xai_tools
            # https://docs.x.ai/developers/tools/citations ; strands_xai 0.6.1 `include` (L173/L402). verbose_streaming
            # streams each server-side tool call as it is made (https://docs.x.ai/developers/tools/web-search).
            kwargs["include"] = ["inline_citations", "web_search_call_output", "x_search_call_output", "verbose_streaming"]
        if reasoning_effort:
            supported = xai_reasoning_efforts(model_id)
            if reasoning_effort not in supported:
                raise ValueError(
                    f"{model_id} does not accept reasoning_effort={reasoning_effort!r}; "
                    + (f"supported: {', '.join(supported)}" if supported else "this model rejects the parameter")
                )
            kwargs["reasoning_effort"] = reasoning_effort
        return xAIModel(**kwargs)

    if provider == "gemini":
        api_key = provider_api_key("gemini")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")
        from google import genai

        thinking: dict[str, Any] = {"include_thoughts": True}
        if reasoning_effort:
            supported = gemini_thinking_levels(model_id)
            if reasoning_effort not in supported:
                raise ValueError(
                    f"{model_id} does not accept thinking_level={reasoning_effort!r}; "
                    + (f"supported: {', '.join(supported)}" if supported else "this model has no thinking control")
                )
            # google-genai ThinkingLevel enum values are upper-case (MINIMAL/LOW/MEDIUM/HIGH).
            thinking["thinking_level"] = reasoning_effort.upper()

        from strands.models.gemini import GeminiModel

        return GeminiModel(
            client_args={"api_key": api_key},
            model_id=model_id,
            params={
                "thinking_config": genai.types.ThinkingConfig(**thinking),
            },
        )

    raise ValueError(f"Unknown provider: {provider}")


def user_memory_config(user_id: str, agent_scope: str = "panel", *, scope: MemoryScope | None = None) -> Any:
    """The user's memory (``core/memory.py``) plus the agent's read-only learned-skills store."""
    from agent.api.core.teaching import get_teaching_service

    return memory_manager_config(user_id, scope, agent=agent_scope,
                                 extra_stores=[get_teaching_service().get_memory_store(user_id, agent_scope)])


def user_memory_tools(user_id: str, agent_scope: str = "panel", scope: MemoryScope | None = None) -> list[Any]:
    """``search_memory`` / ``add_memory`` over the same stores, for ``BidiAgent`` (no plugins)."""
    from agent.api.core.teaching import get_teaching_service

    return live_memory_tools(user_id, scope, agent=agent_scope, extra_stores=[get_teaching_service().get_memory_store(user_id, agent_scope)])


#: Backwards-compatible alias; use ``TransientModelRetryStrategy`` from ``core/retry_policy.py``.
TimeoutRetryStrategy = TransientModelRetryStrategy


def compression_threshold(model: Any) -> float:
    """The native ``compression_threshold`` for ``model``: ``PANEL_CONTEXT_COMPRESSION_THRESHOLD`` of its window, at most
    ``PANEL_CONTEXT_BUDGET_TOKENS`` input tokens.

    The SDK compresses when ``projected_input_tokens / context_window_limit`` reaches the threshold
    (``ConversationManager._on_before_model_call_threshold``), so a token budget is that budget over the model's real
    window. A ``ModelRouter`` is judged by its ``default_model`` (the Build Agent's candidates share one window). A model
    without a known window keeps the share.
    """
    window = getattr(getattr(model, "default_model", model), "context_window_limit", None)
    if not PANEL_CONTEXT_BUDGET_TOKENS or not isinstance(window, int) or window <= 0:
        return PANEL_CONTEXT_COMPRESSION_THRESHOLD
    return min(PANEL_CONTEXT_COMPRESSION_THRESHOLD, PANEL_CONTEXT_BUDGET_TOKENS / window)


def create_panel_agent(
    *,
    provider: ProviderName,
    model_id: str,
    session_id: str,
    user_id: str = "default",
    system_prompt: str,
    extra_tools: list[Any],
    reasoning_effort: str | None = None,
    options: dict | None = None,
    runtime_options: dict | None = None,
    hooks: Sequence[HookProvider] = (),
    browser: str | None = None,
    agent_scope: str = "panel",
    phone: bool = False,
) -> Agent:
    user_id = (user_id or "").strip() or "default"
    """Compose a native 1.56 agent; callers offload this synchronous constructor.

    Runtime constructor overrides are trusted application objects. Their scalar
    values win; hooks/plugins are appended to application hooks/plugins. User
    options are only the five documented configuration fields above.
    """
    from strands import Agent
    from strands.agent.conversation_manager import SlidingWindowConversationManager, SummarizingConversationManager
    from strands.vended_plugins.context_offloader import ContextOffloader
    from strands.hooks.events import AfterInvocationEvent
    from strands.multiagent import AgentSpec
    from strands.tools.executors import ConcurrentToolExecutor, SequentialToolExecutor
    from strands.tools.mcp.mcp_agent_tool import MCPAgentTool
    from strands.vended_plugins.goal import GoalLoop, JudgeConfig
    from strands.vended_plugins.skills import AgentSkills
    from strands.vended_tools import make_graph, make_handoff_to_user, make_swarm

    # Validate the browser target before any model/catalog construction.
    selected_browser = default_browser() if browser is None else browser
    if selected_browser not in BROWSERS:
        raise ValueError(f"browser must be one of {BROWSERS!r}, got {browser!r}")
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider: {provider}")
    options, runtime = dict(options or {}), dict(runtime_options or {})
    unknown = options.keys() - {"context", "tool_execution", "checkpointing", "background", "goal"}
    if unknown:
        raise ValueError(f"Unknown panel options: {sorted(unknown)}")
    context = options.get("context", "auto")
    execution = options.get("tool_execution", "concurrent")
    if context not in ("auto", "agentic", "sliding"):
        raise ValueError("context must be auto, agentic or sliding")
    if execution not in ("concurrent", "sequential"):
        raise ValueError("tool_execution must be concurrent or sequential")
    for key in ("checkpointing", "background"):
        if key in options and not isinstance(options[key], bool):
            raise ValueError(f"{key} must be a boolean")
    goal = options.get("goal", "")
    if not isinstance(goal, str) and not callable(goal):
        raise ValueError("goal must be text or an application validator")
    # Every provider: bounded transient retry strategy covering throttles, timeouts, transport, and 5xx.
    retry = TransientModelRetryStrategy()
    from agent.api.core.provider_clients import is_lifespan_mcp_client

    extra_mcp = [value for value in extra_tools if isinstance(value, MCPClient)]
    if any(isinstance(value, MCPAgentTool) for value in extra_tools):
        raise ValueError("Pass the owning MCPClient in extra_tools, not unowned MCP tool references")
    extra_lifespan_mcp = [client for client in extra_mcp if is_lifespan_mcp_client(client)]
    extra_unpooled_mcp = [client for client in extra_mcp if not is_lifespan_mcp_client(client)]
    local_tools = [value for value in extra_tools if not isinstance(value, MCPClient)]
    from agent.api.core.tool_repair import (
        RepairAdapter, RepairConfig, ToolRepairTrigger, browser_server_env, revision_notice, revision_resolver,
    )

    is_document = agent_scope == "document"
    repair_config = RepairConfig.from_env()
    # Exactly ONE browser MCP server is configured; it is staged on demand through
    # tool_catalog(action="load", name=<server>) with a prefixed, elicitation-accepting client.
    browser_server = server_name(selected_browser)
    from agent.api.core.ren_mcp import (
        LOCAL_SERVER, PHONE_SERVER, hub_client_factory, hub_server_config, local_client_factory, local_server_config,
        phone_clients,
        workspace_clients,
    )

    # The phone (Oubli mobile) and the user's own computer (Desktop Commander there) are two more servers the agent can
    # stage, when this backend is joined to Oubli's hub. A chat started on the phone ([phone]) has the phone's tools from
    # its first message instead.
    phone_server = {} if is_document or phone else hub_server_config()
    local_server = {} if is_document else local_server_config()
    # Apify's tools beyond the core ones every agent has (web_tools.APIFY_CORE_TOOLS), staged on demand like the
    # browser and the phone: their schemas are ~130,000 tokens, too many to send with every model call.
    from agent.api.core.web_tools import APIFY_SERVER, apify_client_factory, apify_server_config, hosted_web_clients

    # Lifespan-owned native MCPClients (Apify core, Firecrawl, connected accounts, MCP Apps, workspace computer)
    # join directly in Agent(tools=[catalog, *shared_mcp_clients]) via Strands' native ToolProvider integration.
    from agent.api.core.connections import connection_clients
    from agent.api.core.mcp_apps import mcp_app_clients

    shared_mcp_clients = list(dict.fromkeys([
        *extra_lifespan_mcp,
        *hosted_web_clients(),
        *(() if is_document else (*connection_clients(user_id), *mcp_app_clients())),
        *((*phone_clients(), *workspace_clients()) if phone and not is_document else ()),
    ]))

    apify_server = {} if is_document else apify_server_config()
    if apify_server:
        from agent.api.core.web_tools import APIFY_PROMPT

        system_prompt += APIFY_PROMPT
    catalog = PanelToolCatalog(
        tools=local_tools, managed_mcp=extra_unpooled_mcp,
        mcp_servers={} if is_document else {**browser_server_config(selected_browser), **phone_server, **local_server, **apify_server},
        # This user's browser MCP server runs their active `server` repair (PYTHONPATH), if any.
        mcp_client_factories={} if is_document else {browser_server: browser_client_factory(
            selected_browser, extra_env=(lambda: browser_server_env(user_id)) if repair_config.enabled else None),
            **({PHONE_SERVER: hub_client_factory()} if phone_server else {}),
            **({LOCAL_SERVER: local_client_factory()} if local_server else {}),
            **({APIFY_SERVER: apify_client_factory()} if apify_server else {})},
    )
    from agent.api.core.threads import ThreadProjection
    hooks = [*hooks]
    if agent_scope not in ("document", "context"):
        # Mirrors this thread into Supabase (threads/thread_messages) on every message change; guests skipped.
        # Document Agent conversations belong to their page (document_conversations), not the thread list;
        # the Context Agent's conversation belongs to the Context widget.
        hooks.append(ThreadProjection(user_id=user_id, session_id=session_id, destination=agent_scope, agent="chat", browser=selected_browser))
    if repair_config.enabled:
        # Order 310: starts a bounded investigation after repeated failures
        # (or one side-effecting failure). The process RepairService supplies its trigger among the
        # runtime hooks (chat._create_runtime_agent); without one (tests, standalone builds) a bare
        # trigger only records guidance.
        if not any(isinstance(hook, ToolRepairTrigger) for hook in runtime.get("hooks", [])):
            hooks.append(ToolRepairTrigger(repair_config, browser=selected_browser))
        # Dynamic loads honour this user's active repaired revisions (other users are unaffected):
        # `file` revisions replace the vendored module; `adapter` revisions apply to any tool (incl. MCP)
        # through the native tool-call hooks.
        catalog.set_revision_resolver(revision_resolver(user_id))
        hooks.append(RepairAdapter(user_id))
    agent = None
    try:
        def model_factory(_name: str) -> Any:
            if session_id and "session_id" in inspect.signature(build_model).parameters:
                return build_model(provider, model_id, reasoning_effort, session_id=session_id)
            return build_model(provider, model_id, reasoning_effort)

        def _formation_member(spec: AgentSpec) -> Agent:
            excluded = {
                "search_memory", "add_memory", "memory", "journal", "remember_person",
                "retrieve_context", "summarize_context", "truncate_context", "pin_context",
                "retrieve_offloaded_content", "skills", "todo_write",
            }
            pool = {t.tool_name: t for t in skill_tools() if t.tool_name not in excluded}
            if spec.tools is None:
                child_tools = list(pool.values())
            else:
                child_tools = [pool[name] for name in spec.tools if name in pool]
            return Agent(
                name=spec.name,
                model=spec.model or model_factory(spec.name),
                system_prompt=(spec.instructions or "") + MEMORY_PROTOCOL,
                tools=child_tools,
                plugins=ensure_pacific_clock(),
                memory_manager={"stores": agent_memory(user_id, agent_scope)},
                callback_handler=None,
                load_tools_from_directory=False,
                sort_tools=True,
            )

        tools_dir = PROJECT_TOOLS_DIR
        storage = get_user_session_storage(user_id)
        local_tool_names = {getattr(value, "tool_name", getattr(value, "__name__", "")) for value in local_tools}
        research_tools = [
            value for value in deep_research_tools(user_id=user_id)
            if getattr(value, "tool_name", "") not in local_tool_names
        ]
        if is_document:
            # Document Agent writes Markdown directly for one document page: give it only research + workflow tools,
            # with no host shell/editor, no MCP servers, no A2A/specialist/music tools, and no repo AGENTS.md injection.
            core = build_core_tools(tools_dir, names=DOCUMENT_TOOL_NAMES)
            catalog.add_tools([*core, *research_tools])
            memory = {"stores": agent_memory(user_id, agent_scope)}
            system_prompt += MEMORY_PROTOCOL
            plugins: list[Any] = []
            # Strands SDK's native Todos plugin (harness builtin_plugins=["todos"] emits a deprecation warning).
            from strands.vended_plugins.todos import Todos
            if PANEL_TODOS:
                plugins.append(Todos())
        else:
            core = build_core_tools(tools_dir, names=PANEL_EXTRA_CORE_TOOL_NAMES)
            catalog.add_tools([
                *core,
                *research_tools,
                create_tool_catalog(catalog, tools_dir),
                make_handoff_to_user(name="ask_user"),
                make_graph(builder=_formation_member),
                make_swarm(builder=_formation_member),
            ])
            from agent.api.core.teaching import create_learned_skill_tools
            def skill_tools() -> list[Any]:
                available = list(agent.tool_registry.registry.values()) if agent is not None else [*core, *local_tools]
                excluded = {
                    "use_skill", "list_learned_skills", "ask_user", "tool_catalog", "create_harness",
                    "subagent", "graph", "swarm",
                }
                return [
                    value for value in available
                    if value.tool_name not in excluded
                    and not value.tool_name.startswith("strands_")
                    and not is_browser_tool(value.tool_name)
                    and not is_deep_research_tool(value.tool_name)
                ]

            catalog.add_tools(create_learned_skill_tools(
                user_id, agent_scope, model_factory, additional_tools=skill_tools(), tool_supplier=skill_tools,
            ))
            from agent.api.core.mcp_apps import mcp_apps_directive

            system_prompt += SKILLS_AND_SPECIALISTS_DIRECTIVE + mcp_apps_directive()
            # Native MemoryManager (core/memory.py): search_memory, add_memory, remember_person, userTurn injection,
            # the second brain and this agent's journal (core/dreaming.py).
            memory = user_memory_config(user_id, agent_scope)
            system_prompt += MEMORY_DIRECTIVE
            # Native A2A client tools over Ron's agents (panel A2A server + RON_A2A_AGENTS).
            from agent.api.core.a2a_tools import a2a_tools
            catalog.add_tools(a2a_tools())
            # Specialists built with strands_harness create_harness, stored in Supabase, invoked in-process.
            from agent.api.core.harness_agents import create_harness_tools
            catalog.add_tools(create_harness_tools(user_id))
            # Vibe's studio (songs, sounds, speech, voices), kept in the user's Vibe library.
            from agent.api.core.studio import VibeTools
            catalog.add_tools(VibeTools(user_id).tools)
            # Oubli Library: publish built apps, static sites, or media to the user's library.
            from agent.api.endpoints.library import library_tools
            catalog.add_tools(library_tools(user_id))
            plugins: list[Any] = []
            # Strands SDK's native Todos plugin (harness builtin_plugins=["todos"] emits a deprecation warning).
            from strands.vended_plugins.todos import Todos
            if PANEL_TODOS:
                plugins.append(Todos())
        if repair_config.enabled and not is_document:
            # userTurn note "<tool> was repaired and is active", once per live session (agent.state).
            plugins.append(revision_notice(user_id))

        # Every skill (library, configured folders, taught) passed directly via create_harness(skills=...).
        skills: AgentSkills | None = None
        if not is_document:
            from agent.api.core.teaching import agent_skills
            skills = AgentSkills(skills=list(agent_skills(user_id, agent_scope)))
        if goal:
            plugins.append(GoalLoop(goal=goal, judge=JudgeConfig(model=model_factory("goal-judge"))
                                    if isinstance(goal, str) else None,
                                    preserve_context=True))

        def pause_gate(event: AfterInvocationEvent) -> None:
            if event.result is None or event.result.stop_reason not in ("end_turn", "stop_sequence"):
                event.resume = None

        from agent.api.core.panel_storage import PromptPreservingSnapshotSessionManager

        panel_model = model_factory("panel")
        kwargs: dict[str, Any] = {
            "model": panel_model, "system_prompt": system_prompt, "tools": [catalog, *shared_mcp_clients],
            "agent_id": thread_agent_id(user_id),
            "session_manager": PromptPreservingSnapshotSessionManager(session_id, storage=storage),
            "storage": storage, "memory_manager": memory,
            "callback_handler": None, "load_tools_from_directory": False,
            "sort_tools": True,
            # Copied by the SDK onto every agent/cycle/model/tool span (tool observation, CAT-49).
            "trace_attributes": trace_attributes(session_id=session_id, user_id=user_id),
            # ``agentic`` is the native ContextManager (summarize_context / truncate_context /
            # pin_context / retrieve_context). It ignores a co-provided conversation manager,
            # so the offloader and SummarizingConversationManager are the other two modes.
            "context_manager": "agentic" if context == "agentic" else False,
            "tool_executor": ConcurrentToolExecutor() if execution == "concurrent" else SequentialToolExecutor(),
            "retry_strategy": retry, "checkpointing": options.get("checkpointing", False),
            "background_tasks": False,
        }
        # strands_harness intervention sugar ("ask" | "smart" | policy | .cedar) onto the
        # native Agent(interventions=...); ask=None parks flagged calls as interrupts.
        from strands_harness.interventions import resolve_interventions
        if context != "agentic":
            # Oversized tool results are stored on this user's session storage (namespaced
            # ``offloader``) and the native ``retrieve_offloaded_content`` tool reads them back.
            # https://strandsagents.com/docs/user-guide/sdk/plugins/context-offloader/index.md
            plugins.append(ContextOffloader(storage=storage))
        if context == "sliding":
            kwargs["conversation_manager"] = SlidingWindowConversationManager()
        elif context == "auto":
            # Native Strands v1.68.0 SummarizingConversationManager summarizes directly via
            # generate_summary(messages, agent.aux_model) without needing an eager second Agent.
            # preserve_recent_messages=4 is the SDK's overflow_protection floor; proactive_compression
            # caps compression at 87% of the model's real window / PANEL_CONTEXT_BUDGET_TOKENS.
            kwargs["conversation_manager"] = SummarizingConversationManager(
                preserve_recent_messages=4,
                proactive_compression={"compression_threshold": compression_threshold(panel_model)},
            )
        kwargs.update(runtime)
        kwargs["plugins"] = ensure_pacific_clock([*plugins, *runtime.get("plugins", [])])
        kwargs["interventions"] = [*(resolve_interventions(PANEL_INTERVENTIONS) if PANEL_INTERVENTIONS else []),
                                   *runtime.get("interventions", [])]
        # Application hooks (e.g. browser availability) register before runtime hooks (order 200).
        from agent.api.core.connections import ConnectionApprovalHook

        kwargs["hooks"] = [*hooks, *([ConnectionApprovalHook()] if not is_document else []), *runtime.get("hooks", [])]
        # The catalog plus lifespan-owned native MCPClients own tools even when runtime overrides are supplied.
        kwargs["tools"] = [catalog, *shared_mcp_clients]
        if options.get("background", True) or kwargs["background_tasks"]:
            # Strands' agentic policy (never always=['*']): the model chooses foreground or background per call.
            background = kwargs["background_tasks"]
            background = dict(background) if isinstance(background, dict) else {}
            background["wait_for_completion"] = True
            # The SDK's own manage-tool name (the harness renames it ``manage_background_task``); the panel
            # stream and tool repair know the SDK name.
            if "manage_tool_name" not in background:
                background["manage_tool_name"] = "strands_manage_background_task"
            never = list(dict.fromkeys([
                *background.get("never", []),
                "tool_catalog", "ask_user", "todo_write",
                *sorted(DEEP_RESEARCH_TOOL_NAMES),
            ]))
            background["never"] = never
            if "always" not in background:
                background.setdefault("agentic", ["*"])
            kwargs["background_tasks"] = background
        # Built by strands_harness create_harness (harness/configure docs): shell, read, write, edit,
        # programmatic_tool_caller and subagent come directly from the harness (never EnvironmentContext,
        # which reads Oubli's own repo cwd/AGENTS.md; Todos passes via plugins=[Todos()] as the harness
        # deprecates builtin_plugins=["todos"]). Document agents keep built-ins off.
        harness: dict[str, Any] = {
            "builtin_tools": {"*": False} if is_document else {
                "*": False, "shell": True, "read": True, "write": True, "edit": True,
                "programmatic_tool_caller": True, "subagent": True,
            },
            "builtin_plugins": [],
            "skills": skills if skills is not None else False,
            "caching": False,
        }
        if skills is not None:
            # use_skill (core/use_skill.py): the harness subagent's copy, rebuilt from these same create_harness
            # arguments; it joins the consumer tools, so the subagent's children carry it too.
            from agent.api.core.use_skill import with_use_skill
            kwargs["tools"] = with_use_skill(create_harness, {
                **harness, "model": kwargs["model"], "context_manager": kwargs["context_manager"],
                "background_tasks": kwargs["background_tasks"], "interventions": kwargs["interventions"],
                "plugins": kwargs["plugins"], "hooks": kwargs["hooks"], "tools": kwargs["tools"],
                "memory": False, "session": False,
            }, skills.get_available_skills())
        agent = create_harness(name="Ron", **harness, **kwargs)
        agent.add_hook(pause_gate, AfterInvocationEvent, order=200)
        catalog.bind(agent)
        return agent
    except BaseException:
        try:
            if agent is not None:
                agent.cleanup()
        finally:
            catalog.close()
        raise


def default_selection() -> tuple[ProviderName, str] | None:
    ready = configured_providers()
    if not ready:
        return None
    provider = DEFAULT_PROVIDER if DEFAULT_PROVIDER in ready else ready[0]
    return provider, provider_default_model(provider)


def _strip_model_prefix(name: str) -> str:
    return name.removeprefix("models/") if name.startswith("models/") else name


NIM_MODELS: tuple[str, ...] = (
    "minimaxai/minimax-m3.1-flash",
    "moonshotai/kimi-k3.1-pro",
    "thinkingmachines/inkling-2-mini",
    "thinkingmachines/inkling-2-small",
    "stepfun-ai/step-5-preview",
    "nvidia/nemotron-3-ultra-550b-a55b",
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "mistralai/mistral-large-4-1t-a52b",
    "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
    "nvidia/nemotron-3.5-bolt-e4b",
    "meta/muse-glimmer-30b",
    "poolside/laguna-xs-2.1",
)


_MODELS_CACHE: dict[ProviderName, tuple[float, list[dict[str, str]]]] = {}
_MODELS_INFLIGHT: dict[tuple[int, ProviderName], asyncio.Task[list[dict[str, str]]]] = {}


def _models_cache_ttl() -> float:
    return float(os.getenv("RON_MODELS_CACHE_TTL_SECONDS", "300.0"))


def _side_feed_context_windows(provider: str, windows: dict[str, int]) -> None:
    if not windows:
        return
    try:
        from agent.api.core import context_windows

        with context_windows._lock:
            existing = dict(context_windows._catalogues.get(provider) or {})
            existing.update(windows)
            context_windows._catalogues[provider] = existing
    except Exception:
        logger.debug("provider=<%s> | context window side-feed skipped", provider, exc_info=True)


def _side_feed_media_capabilities(provider: str, catalogue: dict[str, frozenset[str]]) -> None:
    if not catalogue:
        return
    try:
        from agent.api.core import media_capabilities

        with media_capabilities._lock:
            existing = dict(media_capabilities._catalogues.get(provider) or {})
            existing.update(catalogue)
            media_capabilities._catalogues[provider] = existing
    except Exception:
        logger.debug("provider=<%s> | media capability side-feed skipped", provider, exc_info=True)


async def _fetch_provider_models_async(provider: ProviderName) -> list[dict[str, str]]:
    """Fetch one provider's model catalogue asynchronously via pooled HTTP (or native AsyncAnthropic for Anthropic)."""
    from agent.api.core.provider_clients import shared_http_client

    if provider == "nim":
        if not provider_api_key("nim"):
            return []
        return [
            {
                "id": model_id,
                "owned_by": model_id.split("/", 1)[0] if "/" in model_id else "nvidia",
                "provider": "nim",
            }
            for model_id in NIM_MODELS
        ]

    key = provider_api_key(provider)
    if not key:
        return []

    if provider == "anthropic":
        # CRITICAL: do NOT pass shared_http_client() into AsyncAnthropic — anthropic==2.15.0 uses httpx2.
        from anthropic import AsyncAnthropic

        models: list[dict[str, str]] = []
        windows: dict[str, int] = {}
        media_cat: dict[str, frozenset[str]] = {}
        async with AsyncAnthropic(api_key=key) as client:
            async for item in client.models.list():
                model_id = getattr(item, "id", "") or ""
                if not model_id.startswith("claude-"):
                    continue
                models.append({"id": model_id, "owned_by": "anthropic", "provider": "anthropic"})
                max_in = getattr(item, "max_input_tokens", None)
                if isinstance(max_in, int) and max_in > 0:
                    windows[model_id] = max_in
                caps = getattr(item, "capabilities", None)
                if caps is not None:
                    inputs: set[str] = set()
                    img_cap = getattr(caps, "image_input", None)
                    pdf_cap = getattr(caps, "pdf_input", None)
                    if getattr(img_cap, "supported", False):
                        inputs.add("image")
                    if getattr(pdf_cap, "supported", False):
                        inputs.add("document")
                    if inputs or img_cap is not None or pdf_cap is not None:
                        media_cat[model_id] = frozenset(inputs)
        _side_feed_context_windows("anthropic", windows)
        _side_feed_media_capabilities("anthropic", media_cat)
        return models

    http = shared_http_client()

    if provider == "openai":
        response = await http.get("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {key}"})
        response.raise_for_status()
        payload = response.json()
        return [
            {
                "id": str(item["id"]),
                "owned_by": str(item.get("owned_by") or "openai"),
                "provider": "openai",
            }
            for item in (payload.get("data") or [])
            if item.get("id") and _is_openai_responses_candidate(str(item["id"]))
        ]

    if provider == "telnyx":
        global _TELNYX_CARDS
        response = await http.get(
            f"{TELNYX_INFERENCE_BASE_URL.rstrip('/')}/models",
            headers={"Authorization": f"Bearer {key}"},
        )
        response.raise_for_status()
        payload = response.json()
        data = payload.get("data") or []
        cards = {str(item["id"]): dict(item) for item in data if isinstance(item, dict) and item.get("id")}
        _TELNYX_CARDS = cards
        windows = {
            mid: int(card["context_length"])
            for mid, card in cards.items()
            if isinstance(card.get("context_length"), int) and card["context_length"] > 0
        }
        _side_feed_context_windows("telnyx", windows)
        from agent.api.core.media_capabilities import _telnyx_catalogue

        _side_feed_media_capabilities("telnyx", _telnyx_catalogue(payload))
        return [
            {"id": model_id, "owned_by": str(card.get("organization") or card.get("owned_by") or "telnyx"), "provider": "telnyx"}
            for model_id, card in cards.items()
            if card.get("task") in TELNYX_CHAT_TASKS and "default" in (card.get("service_tiers") or ())
        ]

    if provider == "deepseek":
        global _DEEPSEEK_CARDS
        try:
            response = await http.get(
                f"{DEEPSEEK_BASE_URL.rstrip('/')}/models",
                headers={"Authorization": f"Bearer {key}"},
            )
            response.raise_for_status()
            payload = response.json()
            data = payload.get("data") or []
            cards = {str(item["id"]): dict(item) for item in data if isinstance(item, dict) and item.get("id")}
            _DEEPSEEK_CARDS = cards
            windows = {}
            for mid, card in cards.items():
                w = next(
                    (card.get(f) for f in ("context_length", "max_context_length", "context_window")
                     if isinstance(card.get(f), int) and card[f] > 0),
                    None,
                )
                if w is not None:
                    windows[mid] = w
            _side_feed_context_windows("deepseek", windows)
            from agent.api.core.media_capabilities import _deepseek_catalogue

            _side_feed_media_capabilities("deepseek", _deepseek_catalogue(payload))
            models = [
                {"id": model_id, "owned_by": str(card.get("owned_by") or "deepseek"), "provider": "deepseek"}
                for model_id, card in cards.items()
            ]
        except Exception as error:
            logger.warning("provider=<deepseek>, error=<%s> | model listing failed; falling back to documented models", error)
            models = []
        return models or [
            {"id": model_id, "owned_by": "deepseek", "provider": "deepseek"}
            for model_id in DEEPSEEK_FALLBACK_MODELS
        ]

    if provider == "mistral":
        from mistralai.client import Mistral

        async with Mistral(api_key=key, async_client=http) as client:
            payload = await client.models.list_async()
        items = getattr(payload, "data", None) or []
        models = []
        windows = {}
        media_cat = {}
        for item in items:
            model_id = getattr(item, "id", None) or getattr(item, "name", None)
            if not model_id:
                continue
            mid = str(model_id)
            owned_by = getattr(item, "owned_by", None) or "mistral"
            models.append({"id": mid, "owned_by": str(owned_by), "provider": "mistral"})
            max_ctx = getattr(item, "max_context_length", None)
            aliases = getattr(item, "aliases", None) or []
            if isinstance(max_ctx, int) and max_ctx > 0:
                windows[mid] = max_ctx
                for alias in aliases:
                    if isinstance(alias, str):
                        windows[alias] = max_ctx
            caps = getattr(item, "capabilities", None)
            if caps is not None:
                inputs = frozenset(
                    kind for kind, flag in (("image", getattr(caps, "vision", False)), ("audio", getattr(caps, "audio", False))) if flag
                )
                media_cat[mid] = inputs
                for alias in aliases:
                    if isinstance(alias, str):
                        media_cat[alias] = inputs
        _side_feed_context_windows("mistral", windows)
        _side_feed_media_capabilities("mistral", media_cat)
        return models or [
            {"id": model_id, "owned_by": "mistral", "provider": "mistral"}
            for model_id in MISTRAL_FALLBACK_MODELS
        ]

    if provider == "gemini":
        from google import genai
        from google.genai import types as genai_types

        models = []
        windows = {}
        client = genai.Client(api_key=key, http_options=genai_types.HttpOptions(httpx_async_client=http))
        async for item in await client.aio.models.list():
            model_id = _strip_model_prefix(getattr(item, "name", "") or "")
            actions = getattr(item, "supported_actions", None) or []
            limit = getattr(item, "input_token_limit", None)
            if model_id and isinstance(limit, int) and limit > 0:
                windows[model_id] = limit
                windows[f"models/{model_id}"] = limit
            if not model_id.startswith(("gemini", "gemma")):
                continue
            if actions and "generateContent" not in actions:
                continue
            models.append({"id": model_id, "owned_by": "google", "provider": "gemini"})
        _side_feed_context_windows("gemini", windows)
        models.sort(key=lambda item: 0 if item["id"] == GEMINI_DEFAULT_MODEL else 1)
        return models or [
            {"id": model_id, "owned_by": "google", "provider": "gemini"}
            for model_id in GEMINI_FALLBACK_MODELS
        ]

    if provider == "xai":
        response = await http.get(
            "https://api.x.ai/v1/language-models",
            headers={"Authorization": f"Bearer {key}"},
        )
        response.raise_for_status()
        payload = response.json()
        entries = payload.get("models") if isinstance(payload.get("models"), list) else (payload.get("data") or [])
        models = []
        windows = {}
        for item in entries:
            if not isinstance(item, dict):
                continue
            model_id = _strip_model_prefix(str(item.get("id") or item.get("name") or ""))
            if not model_id:
                continue
            models.append({"id": model_id, "owned_by": "xai", "provider": "xai"})
            ctx = item.get("context_length")
            if isinstance(ctx, int) and ctx > 0:
                windows[model_id] = ctx
                for alias in item.get("aliases") or []:
                    if isinstance(alias, str):
                        windows[alias] = ctx
        _side_feed_context_windows("xai", windows)
        from agent.api.core.media_capabilities import _xai_catalogue

        _side_feed_media_capabilities("xai", _xai_catalogue(payload))
        return models

    raise ValueError(f"Unknown provider: {provider}")


async def list_provider_models_async(provider: ProviderName, *, force_refresh: bool = False) -> list[dict[str, str]]:
    """TTL-cached, single-flight async model catalogue listing for one provider."""
    now = time.monotonic()
    if not force_refresh:
        cached = _MODELS_CACHE.get(provider)
        if cached is not None and now - cached[0] < _models_cache_ttl():
            return list(cached[1])
    inflight_key = (id(asyncio.get_running_loop()), provider)
    task = _MODELS_INFLIGHT.get(inflight_key)
    if task is None or task.done():
        async def _run() -> list[dict[str, str]]:
            result = await _fetch_provider_models_async(provider)
            _MODELS_CACHE[provider] = (time.monotonic(), list(result))
            return result

        task = asyncio.create_task(_run())
        _MODELS_INFLIGHT[inflight_key] = task
    try:
        return list(await asyncio.shield(task))
    finally:
        if task.done() and _MODELS_INFLIGHT.get(inflight_key) is task:
            _MODELS_INFLIGHT.pop(inflight_key, None)


def list_provider_models(provider: ProviderName) -> list[dict[str, str]]:
    """Live catalogue for one provider. Raises on hard failures; callers log and skip."""
    if provider == "nim":
        if not provider_api_key("nim"):
            return []
        return [
            {
                "id": model_id,
                "owned_by": model_id.split("/", 1)[0] if "/" in model_id else "nvidia",
                "provider": "nim",
            }
            for model_id in NIM_MODELS
        ]

    if provider == "telnyx":
        if not provider_api_key("telnyx"):
            return []
        # Chat models Telnyx hosts itself. External models (openai/, anthropic/, google/gemini-, Groq/) omit
        # ``service_tiers`` ("The service_tiers field is omitted for externally hosted models") and answer 400
        # without a customer key (``api_key_ref``); a model without the ``default`` tier answers 400 "does not
        # support service_tier default" unless the request names its tier (live 2026-11-13).
        return [
            {"id": model_id, "owned_by": str(card.get("organization") or card.get("owned_by") or "telnyx"),
             "provider": "telnyx"}
            for model_id, card in telnyx_catalogue(refresh=True).items()
            if card.get("task") in TELNYX_CHAT_TASKS and "default" in (card.get("service_tiers") or ())
        ]

    if provider in ("openai", "anthropic"):
        if not provider_api_key(provider):
            return []
        if provider == "openai":
            from openai import OpenAI

            client = OpenAI(**_native_client_args(provider))
        else:
            from anthropic import Anthropic

            client = Anthropic(**_native_client_args(provider))
        models = []
        # Both SDK page objects iterate across pages. Never fabricate catalogue
        # entries on API failure.
        with client:
            for item in client.models.list():
                model_id = getattr(item, "id", "") or ""
                if provider == "openai" and not _is_openai_responses_candidate(model_id):
                    continue
                if provider == "anthropic" and not model_id.startswith("claude-"):
                    continue
                models.append({
                    "id": model_id,
                    "owned_by": getattr(item, "owned_by", None) or provider,
                    "provider": provider,
                })
        return models

    if provider == "xai":
        if not provider_api_key("xai"):
            return []
        from xai_sdk import Client

        client = Client(api_key=provider_api_key("xai"))
        models = []
        for item in client.models.list_language_models():
            model_id = _strip_model_prefix(getattr(item, "name", "") or "")
            if model_id:
                models.append({"id": model_id, "owned_by": "xai", "provider": "xai"})
        return models

    if provider == "gemini":
        if not provider_api_key("gemini"):
            return []
        from google import genai

        client = genai.Client(api_key=provider_api_key("gemini"))
        models = []
        for item in client.models.list():
            model_id = _strip_model_prefix(getattr(item, "name", "") or "")
            actions = getattr(item, "supported_actions", None) or []
            if not model_id.startswith(("gemini", "gemma")):
                continue
            if actions and "generateContent" not in actions:
                continue
            models.append({"id": model_id, "owned_by": "google", "provider": "gemini"})
        models.sort(key=lambda item: 0 if item["id"] == GEMINI_DEFAULT_MODEL else 1)
        return models or [
            {"id": model_id, "owned_by": "google", "provider": "gemini"}
            for model_id in GEMINI_FALLBACK_MODELS
        ]

    if provider == "deepseek":
        if not provider_api_key("deepseek"):
            return []
        try:
            cards = deepseek_catalogue(refresh=True)
            models = [
                {"id": model_id, "owned_by": str(card.get("owned_by") or "deepseek"), "provider": "deepseek"}
                for model_id, card in cards.items()
            ]
        except Exception as error:
            logger.warning("provider=<deepseek>, error=<%s> | model listing failed; falling back to documented models", error)
            models = []
        return models or [
            {"id": model_id, "owned_by": "deepseek", "provider": "deepseek"}
            for model_id in DEEPSEEK_FALLBACK_MODELS
        ]

    if provider == "mistral":
        if not provider_api_key("mistral"):
            return []
        from mistralai.client import Mistral

        client = Mistral(api_key=provider_api_key("mistral"))
        payload = client.models.list()
        items = getattr(payload, "data", None) or []
        models = []
        for item in items:
            model_id = getattr(item, "id", None) or getattr(item, "name", None)
            if not model_id:
                continue
            owned_by = getattr(item, "owned_by", None) or "mistral"
            models.append({"id": str(model_id), "owned_by": str(owned_by), "provider": "mistral"})
        return models or [
            {"id": model_id, "owned_by": "mistral", "provider": "mistral"}
            for model_id in MISTRAL_FALLBACK_MODELS
        ]

    raise ValueError(f"Unknown provider: {provider}")


def _is_openai_responses_candidate(model_id: str) -> bool:
    """Catalogue heuristic, not a hosted-tool/effort compatibility guarantee.

    The OpenAI models endpoint exposes no Responses capability flag. Exclude
    known non-Responses families; the API remains authoritative for new ids.
    """
    return model_id.startswith(("gpt-4o", "gpt-4.1", "gpt-5", "o1", "o3", "o4")) and not any(
        marker in model_id
        for marker in (
            "realtime", "audio", "transcribe", "tts", "search", "chat", "instruct", "diarize",
            "o1-mini", "o1-preview",
        )
    )
