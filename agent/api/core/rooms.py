"""Squad's live rooms: who may join one, and who sits in it.

A room is LiveKit Cloud's (https://docs.livekit.io/home/get-started/authentication/): the app joins with a token signed
here, and the token asks LiveKit for the speakers (``agent/rooms/worker.py``) when the first person opens the room
(https://docs.livekit.io/agents/server/agent-dispatch/). The run's owner opens it; anyone else is a signed-in Oubli user
the owner invited by email.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Final, TypedDict

from livekit import api
from pydantic import TypeAdapter

from agent.api.core import config as app_config
from agent.api.core.panel_agent import ProviderName
from agent.api.core.panel_storage import get_panel_storage
from agent.api.core.podcast import EPISODE_JSON, FOLDER as PODCAST, Evidence, read_episode
from agent.api.core.round_table import FOLDER as ROUND_TABLE, TABLE_JSON, read_table
from agent.rooms.cast import AGENT_NAME, Cast, CastLine, JobMetadata, Kind, RoomModel, Seat, cast_file

FOLDERS: Final[dict[Kind, str]] = {"podcast": PODCAST, "screening": PODCAST, "round_table": ROUND_TABLE}
#: Each provider's own LiveKit plugin or helper. LiveKit has none for NVIDIA's models, and its Telnyx helper takes no
#: output limit, so those two go to their OpenAI-compatible addresses through OpenAI's plugin. Claude and Telnyx carry
#: the only output limits Oubli sends.
_MODELS: Final[dict[ProviderName, RoomModel]] = {
    "mistral": RoomModel(plugin="mistralai", model="", key_names=["MISTRAL_API_KEY"]),
    "gemini": RoomModel(plugin="google", model="", key_names=["GEMINI_API_KEY", "GOOGLE_API_KEY"]),
    "anthropic": RoomModel(plugin="anthropic", model="", key_names=["ANTHROPIC_API_KEY"], max_tokens=128000),
    "openai": RoomModel(plugin="openai", model="", key_names=["OPENAI_API_KEY"]),
    "xai": RoomModel(plugin="xai", model="", key_names=["XAI_API_KEY"]),
    "nim": RoomModel(plugin="openai", model="", key_names=["NVIDIA_NIM_API_KEY"], base_url=app_config.NVIDIA_NIM_BASE_URL),
    "deepseek": RoomModel(plugin="deepseek", model="", key_names=["DEEPSEEK_API_KEY"]),
    "telnyx": RoomModel(plugin="openai", model="", key_names=["TELNYX_API_KEY"],
                        base_url=app_config.TELNYX_INFERENCE_BASE_URL, max_tokens=app_config.TELNYX_MAX_OUTPUT_TOKENS),
}

_SPOKEN = (
    "Everything you write is spoken aloud in your own voice, so write only the words you say, the way people talk. What "
    "others say comes to you with their name in front."
)
_EVIDENCE = (
    "When a point rests on a piece of the evidence below, write its id in square brackets right after the point, like "
    "[{example}]: it is shown on the screen and never spoken. Say so when the evidence doesn't answer something."
)


class RoomPass(TypedDict):
    """What the app joins a room with."""

    url: str
    token: str


class Invitation(TypedDict):
    session_id: str
    #: The run's owner, and the name they invited as.
    owner: str
    invited_by: str
    title: str


class OpenInvitation(Invitation):
    #: What the run has to join, now.
    rooms: list[Kind]


def shared_rooms(workspace: Path) -> list[Kind]:
    """The rooms the owner and the people they invite share."""
    screening: list[Kind] = ["screening"] if (workspace / EPISODE_JSON).is_file() else []
    return [*screening, "round_table"] if (workspace / TABLE_JSON).is_file() else screening


def _evidence(evidence: list[Evidence]) -> str:
    if not evidence:
        return ""
    listed = "\n".join(f"[{item.id}] {item.claim} ({item.source})" for item in evidence)
    return f"{_EVIDENCE.format(example=evidence[0].id)}\n\nThe evidence:\n{listed}"


def _hosts(workspace: Path, model: RoomModel, kind: Kind) -> Cast | None:
    episode = read_episode(workspace)
    if episode is None:
        return None
    script = "\n".join(f"{number}. {line.host}: {line.text}" for number, line in enumerate(episode.lines, start=1))
    seats = [
        Seat(name=host.name, voice=host.voice, instructions="\n\n".join(filter(None, [
            f"You are {host.name}, a host of the podcast episode \"{episode.title}\". {host.about}",
            f"The other hosts: {', '.join(other.name for other in episode.hosts if other.name != host.name)}.",
            "A listener can stop the episode to talk with you. Answer them; when they go back to it, it goes on from the line "
            "it stopped at, so don't read the script to them or start the episode again, and don't give away what comes "
            "later unless they ask. When another host should answer, or has something to add, hand them the floor with "
            "`give_the_floor`.",
            _SPOKEN, _evidence(episode.evidence), f"The episode's script, by line:\n{script}",
        ])))
        for host in episode.hosts
    ]
    return Cast(kind=kind, model=model, seats=seats, evidence=[item.id for item in episode.evidence],
                lines=[CastLine(host=line.host, text=line.text, file=line.file) for line in episode.lines])


def _table(workspace: Path, model: RoomModel) -> Cast | None:
    table = read_table(workspace)
    if table is None:
        return None
    people = "\n".join([f"- {table.moderator.name}, the moderator. {table.moderator.about}",
                        *(f"- {expert.name}. {expert.about} Their position: {expert.position}" for expert in table.experts)])
    questions = "\n".join(f"- {question}" for question in table.questions)
    shared = "\n\n".join(filter(None, [
        f"The table:\n{people}", f"What it takes up:\n{questions}",
        "People listen in and can join the conversation at any moment. When one does, answer them first, or hand the floor "
        "to whoever should answer.",
        _SPOKEN, _evidence(table.evidence),
    ]))
    moderator = Seat(name=table.moderator.name, voice=table.moderator.voice, instructions=(
        f"You are {table.moderator.name}, the moderator of a live round table on {table.topic}. {table.moderator.about}\n\n"
        "Open it, take the table through its questions, put the experts' disagreements to each other and draw the people "
        "listening in. After you speak, hand the floor to the expert who should speak next with `give_the_floor`. Keep "
        "the floor with yourself only to hear from the people listening, or once the table has done its work and you "
        f"have closed it.\n\n{shared}"))
    experts = [
        Seat(name=expert.name, voice=expert.voice, instructions=(
            f"You are {expert.name}, an expert at a live round table on {table.topic}. {expert.about}\n\n"
            f"Your position: {expert.position}\n\n"
            "Argue it from the evidence, answer what the others say, and change your mind when they are right. Make one "
            "point at a time, then hand the floor with `give_the_floor` to the expert you are answering or want to hear, "
            f"or to {table.moderator.name}.\n\n{shared}"))
        for expert in table.experts
    ]
    return Cast(kind="round_table", model=model, seats=[moderator, *experts],
                evidence=[item.id for item in table.evidence])


def join(*, session_id: str, workspace: Path, kind: Kind, identity: str, name: str, provider: ProviderName,
         model_id: str, reasoning_effort: str | None) -> RoomPass | None:
    """A pass to the run's room, or None while the run has no episode or table."""
    model = _MODELS[provider].model_copy(update={"model": model_id, "reasoning_effort": reasoning_effort})
    cast = _table(workspace, model) if kind == "round_table" else _hosts(workspace, model, kind)
    if cast is None:
        return None
    folder = FOLDERS[kind]
    (workspace / folder / cast_file(kind)).write_text(cast.model_dump_json(indent=1), encoding="utf-8")
    room = f"{session_id}-{kind}"
    token = (
        api.AccessToken(app_config.LIVEKIT_API_KEY, app_config.LIVEKIT_API_SECRET)
        .with_identity(identity).with_name(name)
        .with_grants(api.VideoGrants(room_join=True, room=room))
        .with_room_config(api.RoomConfiguration(agents=[api.RoomAgentDispatch(
            agent_name=AGENT_NAME, metadata=JobMetadata(run=session_id, folder=folder, kind=kind).model_dump_json())]))
        .to_jwt()
    )
    return {"url": app_config.LIVEKIT_URL, "token": token}


_INVITATIONS: Final[TypeAdapter[list[Invitation]]] = TypeAdapter(list[Invitation])


def _invitations_key(email: str) -> str:
    return f"deep_research/invitations/{hashlib.sha256(email.strip().lower().encode()).hexdigest()}.json"


async def invitations(email: str) -> list[Invitation]:
    """The runs this account was invited to, newest first."""
    raw = await get_panel_storage().read(_invitations_key(email))
    return [] if raw is None else _INVITATIONS.validate_json(raw)


async def invite(email: str, invitation: Invitation) -> None:
    kept = [item for item in await invitations(email) if item["session_id"] != invitation["session_id"]]
    await get_panel_storage().write(_invitations_key(email), json.dumps([invitation, *kept]).encode())


async def uninvite(email: str, session_id: str) -> None:
    kept = [item for item in await invitations(email) if item["session_id"] != session_id]
    await get_panel_storage().write(_invitations_key(email), json.dumps(kept).encode())
