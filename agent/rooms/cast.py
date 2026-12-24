"""Who speaks in a live room: Squad's API writes it into the run's workspace (``agent/api/core/rooms.py``), and the room's
worker (``agent/rooms/worker.py``), which runs in an environment of its own, reads it there."""

from __future__ import annotations

from typing import Final, Literal

from pydantic import BaseModel

#: A round table talks by itself until someone speaks. A podcast's hosts only talk with the listener whose own player
#: stopped; in a screening they play the episode in the room, for everyone there, and talk with whoever joins them.
Kind = Literal["podcast", "screening", "round_table"]
#: The worker's name in LiveKit, which a room's token asks for.
AGENT_NAME: Final[str] = "oubli-rooms"
#: The worker's participant attribute that names the speaker who has the floor, or ``NOBODY``.
FLOOR: Final[str] = "oubli.floor"
#: The one that names the person in the conversation, by identity, or ``NOBODY``.
GUEST: Final[str] = "oubli.guest"
#: Their value when there is none: LiveKit deletes an attribute that is set to "".
NOBODY: Final[str] = "-"


class RoomModel(BaseModel):
    """The run's model, as its LiveKit plugin takes it."""

    plugin: Literal["mistralai", "anthropic", "google", "openai", "xai", "deepseek"]
    model: str
    #: The environment variables that can hold its key, the first one set wins.
    key_names: list[str]
    base_url: str | None = None
    max_tokens: int | None = None
    reasoning_effort: str | None = None


class Seat(BaseModel):
    name: str
    #: A Deepgram Flux TTS voice.
    voice: str
    instructions: str


class CastLine(BaseModel):
    host: str
    text: str
    #: The recorded line, beside the cast.
    file: str


class Cast(BaseModel):
    kind: Kind
    model: RoomModel
    #: The first one opens a round table, and takes the floor back when nobody passed it on.
    seats: list[Seat]
    #: The ids of the evidence a speaker can point to, written ``[id]``: shown, never spoken.
    evidence: list[str]
    #: The episode, so the host the listener stopped is the one who answers.
    lines: list[CastLine] = []


class Said(BaseModel):
    """One turn of the conversation."""

    speaker: str
    text: str
    at: float
    person: bool = False


class JobMetadata(BaseModel):
    run: str
    #: The room's folder in the run's workspace.
    folder: str
    kind: Kind


def cast_file(kind: Kind) -> str:
    return f"{kind}.room.json"


def transcript_file(kind: Kind) -> str:
    return f"{kind}.transcript.json"


class Stopped(BaseModel):
    """What the app sends when someone joins the conversation."""

    #: The episode's line that was playing, from 0.
    line: int | None = None


class Transcript(BaseModel):
    said: list[Said] = []
