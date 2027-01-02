"""The owner's two ElevenLabs agents in the model picker: every model they can run on, as ElevenLabs lists it, xAI's through
ElevenLabs' own setting for a model at another address, and what each person picked. ElevenLabs keeps a person's pick on
their own version of the agent, which follows the owner's changes (https://elevenlabs.io/docs/eleven-agents/operate/versioning),
and opens a conversation on that version with a signed link
(https://elevenlabs.io/docs/eleven-agents/customization/authentication#using-signed-urls). The conversation itself runs
between the app and ElevenLabs. Only these calls are made here, because they take the API key, which no app may hold
(https://elevenlabs.io/docs/api-reference/authentication)."""

import asyncio
import logging
import os
from collections import defaultdict
from collections.abc import AsyncIterator
from functools import cache
from itertools import count
from typing import Literal, get_args

from elevenlabs import AsyncElevenLabs
from elevenlabs.core.api_error import ApiError
from elevenlabs.types import (
    ConvAiSecretLocator, ConversationalConfig, CustomLlm, LlmInfoModel, PromptAgentApiModelOutputBackupLlmConfig, RealtimeModel,
)
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ValidationError

from agent.api.core.context_windows import provider_context_window
from agent.api.core.panel_agent import list_provider_models, xai_reasoning_efforts
from agent.api.endpoints.chat import Identifier

logger = logging.getLogger(__name__)

Kind = Literal["text", "voice"]

#: The owner's agents, as the apps open them.
AGENTS: dict[Kind, str] = {"text": "agent_9601m623qa72ffs9cyy3ezc0p6tb", "voice": "agent_2901m620nzwrev2r7ekqpydcxe25"}
#: The realtime models a voice agent can run on, newest first. ElevenLabs has no call that lists them: its SDK's type does.
REALTIME: list[str] = list(reversed(get_args(get_args(RealtimeModel)[0])))
#: What ElevenLabs calls a model at another address (https://elevenlabs.io/docs/eleven-agents/customization/llm/custom-llm).
OUTSIDE = "custom-llm"
#: xAI's address, with the owner's xAI key among the secrets of the agents' workspace.
XAI = CustomLlm(url="https://api.x.ai/v1", api_type="responses", api_key=ConvAiSecretLocator(secret_id="PSA0TvW8StsFz4IB62fo"))


class Settings(BaseModel):
    """What a person picks for an agent, under ElevenLabs' own names."""

    llm: str
    reasoning_effort: str | None = None
    service_tier: str = "standard"
    backup_llm_config: PromptAgentApiModelOutputBackupLlmConfig
    cascade_timeout_seconds: float
    #: The realtime model a voice agent runs on; without one it runs on `llm`.
    realtime_model: str | None = None


class Agent(BaseModel):
    """An agent in the picker: its models, the owner's settings, and the person's."""

    models: list[LlmInfoModel]
    realtime: list[str]
    default: Settings
    mine: Settings


class Pick(BaseModel):
    user_id: Identifier
    settings: Settings


class Refusal(BaseModel):
    """What ElevenLabs answers when it refuses (https://elevenlabs.io/docs/eleven-api/resources/errors)."""

    class Detail(BaseModel):
        message: str

    detail: Detail


async def _in_their_words() -> AsyncIterator[None]:
    """A refusal reaches the person in ElevenLabs' own words."""
    try:
        yield
    except ApiError as error:
        try:
            reason = Refusal.model_validate(error.body).detail.message
        except ValidationError:
            reason = f"{error.status_code} {error.body}"
        raise HTTPException(502, f"ElevenLabs: {reason}") from error


@cache
def elevenlabs() -> AsyncElevenLabs:
    """ElevenLabs on a key of the workspace the agents are in, which isn't the one Vibe makes things in."""
    key = os.environ.get("ELEVENLABS_AGENTS_API_KEY")
    if not key:
        raise HTTPException(503, "ElevenLabs isn't set up on the server: ELEVENLABS_AGENTS_API_KEY is missing.")
    return AsyncElevenLabs(api_key=key)


router = APIRouter(prefix="/elevenlabs", dependencies=[Depends(_in_their_words)])
#: One request at a time brings a person's version up to date.
_updating: defaultdict[tuple[Kind, str], asyncio.Lock] = defaultdict(asyncio.Lock)


async def _settings(kind: Kind, version: str | None = None) -> Settings:
    """The settings of a person's version, or the owner's own."""
    config = (await elevenlabs().conversational_ai.agents.get(AGENTS[kind], branch_id=version)).conversation_config.model_dump()
    prompt = config["agent"]["prompt"]
    if prompt["llm"] == OUTSIDE:
        prompt["llm"] = prompt["custom_llm"]["model_id"]
    return Settings.model_validate({**prompt, "realtime_model": config.get("realtime_model")})


async def _save(kind: Kind, version: str, settings: Settings) -> None:
    """Keeps settings on a person's version. Where ElevenLabs goes by the model instead, the owner's stand: it runs the LLM
    under a realtime model itself, and takes none at another address there
    (https://elevenlabs.io/docs/eleven-agents/customization/realtime-models); and it turns tools at the same time off with a
    model at another address, which would stay off after the next pick."""
    agents = elevenlabs().conversational_ai.agents
    owners = (await agents.get(AGENTS[kind])).conversation_config.model_dump()["agent"]["prompt"]
    prompt = {**settings.model_dump(exclude={"realtime_model"}), "custom_llm": None,
              "enable_parallel_tool_calls": owners["enable_parallel_tool_calls"]}
    if settings.realtime_model:
        prompt |= {name: owners[name] for name in ("llm", "reasoning_effort", "service_tier")}
    elif settings.llm.startswith("grok"):
        prompt |= {"llm": OUTSIDE, "custom_llm": XAI.model_copy(update={"model_id": settings.llm})}
    config = ConversationalConfig.model_validate({"realtime_model": settings.realtime_model, "agent": {"prompt": prompt}})
    _ = await agents.update(AGENTS[kind], branch_id=version, conversation_config=config)


async def _version(kind: Kind, user_id: str) -> str | None:
    """The person's own version of the agent; none until they pick something.

    ElevenLabs brings it up to date after each change of the owner's by itself, unless both changed the same setting. Then it
    takes the owner's settings, so nothing collides, the rest of the owner's changes, and the person's pick again."""
    branches = elevenlabs().conversational_ai.agents.branches
    async with _updating[kind, user_id]:
        for page in count(1):
            listed = (await branches.list(AGENTS[kind], page=page)).results
            for branch in listed:
                if branch.name != f"Oubli {user_id}":
                    continue
                attempt = branch.sync_status and branch.sync_status.last_attempt
                if attempt and attempt.outcome in ("conflict", "rejected", "error"):
                    owners, mine = await asyncio.gather(_settings(kind), _settings(kind, branch.id))
                    try:
                        await _save(kind, branch.id, owners)
                        await branches.rebase(AGENTS[kind], branch.id)
                    finally:
                        await _save(kind, branch.id, mine)
                return branch.id
            if not listed:
                return None


def _grok() -> list[dict[str, object]]:
    """xAI's models, by what sets each apart from any other model at another address. Its multi-agent one isn't among them:
    it takes no tools (https://docs.x.ai/developers/model-capabilities/text/multi-agent#limitations)."""
    try:
        listed = [model["id"] for model in list_provider_models("xai")]
    except Exception as error:  # xAI's outage hides none of ElevenLabs' models.
        logger.warning("xai model list failed: %s", error)
        return []
    return [{"llm": llm, "max_context_limit": window, "available_reasoning_efforts": list(xai_reasoning_efforts(llm)), "billed_by": "xAI"}
            for llm in listed if "multi-agent" not in llm and (window := provider_context_window("xai", llm))]


@router.get("/{kind}")
async def agent(kind: Kind, user_id: Identifier) -> Agent:
    listed, grok, default, version = await asyncio.gather(
        elevenlabs().conversational_ai.llm.list(), asyncio.to_thread(_grok), _settings(kind), _version(kind, user_id))
    models: list[LlmInfoModel] = []
    for model in listed.llms:
        if model.llm == OUTSIDE:
            models += [model.model_copy(update=one) for one in grok]
        elif not (model.deprecation_info and model.deprecation_info.is_deprecated):
            models.append(model)
    return Agent(models=models, realtime=REALTIME if kind == "voice" else [], default=default,
                 mine=await _settings(kind, version) if version else default)


@router.put("/{kind}", status_code=204)
async def pick(kind: Kind, picked: Pick) -> None:
    agents = elevenlabs().conversational_ai.agents
    version = await _version(kind, picked.user_id)
    if not version:
        owners = await agents.get(AGENTS[kind])
        version = (await agents.branches.create(AGENTS[kind], parent_version_id=owners.version_id or "", name=f"Oubli {picked.user_id}",
                                                description="Picked in Oubli's model picker.")).created_branch_id
        _ = await agents.branches.update(AGENTS[kind], version, auto_rebase=True)
    await _save(kind, version, picked.settings)


@router.get("/{kind}/session")
async def session(kind: Kind, user_id: Identifier) -> dict[str, str]:
    """What opens a conversation on the person's version, under the name ElevenLabs' app SDKs take it by: a link for a typed
    one, a token for a spoken one."""
    version = await _version(kind, user_id)
    conversations = elevenlabs().conversational_ai.conversations
    if kind == "text":
        return {"signedUrl": (await conversations.get_signed_url(agent_id=AGENTS[kind], branch_id=version)).signed_url}
    return {"conversationToken": (await conversations.get_webrtc_token(agent_id=AGENTS[kind], branch_id=version)).token}
