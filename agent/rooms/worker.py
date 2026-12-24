"""The voices in Squad's live rooms: a round table's moderator and experts, and a podcast's hosts, who
answer questions and can play their episode in the room.

LiveKit Agents, as its docs write it (https://docs.livekit.io/agents/logic/agents-handoffs/): one ``AgentSession`` for the
room, one ``Agent`` with its own voice for each speaker and a tool that hands the floor to another speaker. A person presses
a button to join the conversation; the speakers hear of it, and from then on LiveKit takes the turns: Deepgram Flux hears
when they are done, and they cut in by talking (https://docs.livekit.io/agents/logic/turns/). It dials out to LiveKit Cloud, so nothing on the server is opened for it. It runs in its own environment
(``agent/rooms/requirements.txt``): ``python -m agent.rooms.worker start``.
"""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine
import os
from pathlib import Path
import time

from livekit import rtc
from livekit.agents import (
    NOT_GIVEN, Agent, AgentServer, AgentSession, ChatContext, ChatMessage, ConversationItemAddedEvent, JobContext,
    NotGivenOr, RunContext, SpeechCreatedEvent, StopResponse, ToolError, TurnHandlingOptions, cli, function_tool, room_io,
)
from livekit.agents.utils.audio import audio_frames_from_file
from livekit.agents.voice.transcription.text_transforms import replace
from livekit.agents.voice.speech_handle import SpeechHandle
from livekit.plugins import anthropic, deepgram, google, mistralai, openai
from openai.types import Reasoning, ReasoningEffort
from pydantic import TypeAdapter

from agent.rooms.cast import (
    AGENT_NAME, FLOOR, GUEST, NOBODY, Cast, JobMetadata, RoomModel, Said, Seat, Stopped, Transcript, cast_file, transcript_file,
)


def build_llm(
    model: RoomModel,
) -> mistralai.LLM | google.LLM | anthropic.LLM | openai.LLM | openai.responses.LLM:
    """The run's model through its own LiveKit plugin (https://docs.livekit.io/agents/models/llm/)."""
    key = next((os.environ[name] for name in model.key_names if os.environ.get(name)), "")
    effort = TypeAdapter(ReasoningEffort).validate_python(model.reasoning_effort)
    if model.plugin == "mistralai":
        return mistralai.LLM(model=model.model, api_key=key)
    if model.plugin == "google":
        return google.LLM(model=model.model, api_key=key)
    if model.plugin == "anthropic":
        return anthropic.LLM(model=model.model, api_key=key,
                             max_tokens=NOT_GIVEN if model.max_tokens is None else model.max_tokens)
    reasoning_effort = NOT_GIVEN if effort is None else effort
    if model.plugin == "xai":
        return openai.LLM.with_x_ai(model=model.model, api_key=key, reasoning_effort=reasoning_effort)
    if model.plugin == "deepseek":
        return openai.LLM.with_deepseek(model=model.model, api_key=key, reasoning_effort=reasoning_effort)
    if model.base_url is None:
        # The run's effort, or OpenAI's own default: left out, the plugin turns reasoning down or off.
        return openai.responses.LLM(model=model.model, api_key=key, reasoning=Reasoning(effort=effort))
    return openai.LLM(model=model.model, api_key=key, base_url=model.base_url,
                      reasoning_effort=reasoning_effort,
                      max_completion_tokens=NOT_GIVEN if model.max_tokens is None else model.max_tokens)


def named(person: rtc.RemoteParticipant) -> str:
    return person.name or "Someone"


class Room:
    """What the speakers share: who sits here, what was said, who has come in and who is in the conversation."""

    def __init__(self, room: rtc.Room, cast: Cast, folder: Path) -> None:
        self.room = room
        self.cast = cast
        self.seats = {seat.name: seat for seat in cast.seats}
        self.file = folder / transcript_file(cast.kind)
        self.said: list[Said] = (Transcript.model_validate_json(self.file.read_text(encoding="utf-8")).said
                                 if self.file.is_file() else [])
        self.lead = cast.seats[0]
        #: The person who is in the conversation, from their press until they press again or leave.
        self.person: rtc.RemoteParticipant | None = None
        #: Who came into the room and hasn't been welcomed, by identity.
        self.arrived: dict[str, str] = {}
        self.floor = ""
        self.stopped = Stopped()
        #: A screening's next line.
        self.line = 0
        self.tasks: set[asyncio.Task[None]] = set()

    def keep(self, speaker: str, text: str, *, person: bool = False) -> None:
        self.said.append(Said(speaker=speaker, text=text, at=time.time(), person=person))
        self.file.write_text(Transcript(said=self.said).model_dump_json(indent=1), encoding="utf-8")

    def heard_by(self, name: str) -> ChatContext:
        """The conversation as this speaker took part in it: their own words, and everyone else's by name."""
        chat = ChatContext.empty()
        for said in self.said:
            if said.speaker == name and not said.person:
                chat.add_message(role="assistant", content=said.text)
            else:
                chat.add_message(role="user", content=f"{said.speaker}: {said.text}")
        return chat

    def instructions(self, seat: Seat) -> str:
        """The seat's own, and who is in the conversation."""
        if self.person is None:
            return seat.instructions
        line = "" if self.stopped.line is None else f" They stopped the episode at line {self.stopped.line + 1}."
        return f"{seat.instructions}\n\n{named(self.person)} is in the conversation now: the words you hear are theirs.{line}"

    def welcome(self) -> str:
        """What to say to the people who came in since the last welcome, "" when there are none."""
        names = " and ".join(self.arrived.values())
        self.arrived.clear()
        return names and f"{names} just came into the room. Welcome them in a few words, by name if you have it."

    def later(self, work: Coroutine[None, None, None]) -> None:
        task = asyncio.create_task(work)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    async def show_floor(self, name: str) -> None:
        self.floor = name
        await self.room.local_participant.set_attributes({FLOOR: name})

    async def show_guest(self) -> None:
        await self.room.local_participant.set_attributes({GUEST: NOBODY if self.person is None else self.person.identity})


class Speaker(Agent):
    """One seat at the table, in its own voice."""

    def __init__(self, seat: Seat, room: Room, opening: str = "", *, opens: bool = True) -> None:
        super().__init__(instructions=room.instructions(seat), tts=deepgram.TTSv2(model=seat.voice))
        self.name = seat.name
        self.place = room
        #: What to do with the floor, besides answering what was said last.
        self.opening = opening
        #: Whether they speak as soon as they have the floor.
        self.opens = opens
        self.passed = False

    async def on_enter(self) -> None:
        await self.update_chat_ctx(self.place.heard_by(self.name))
        if not self.opens:
            return
        welcome = self.place.welcome() if self.name == self.place.lead.name else ""
        await self.place.show_floor(self.name)
        self.session.generate_reply(instructions=" ".join(filter(None, [self.opening, welcome])) or NOT_GIVEN)

    async def on_user_turn_completed(self, turn_ctx: ChatContext, new_message: ChatMessage) -> None:
        """Keep what the person said, before this speaker answers."""
        if self.place.person is None:
            raise StopResponse()
        self.place.keep(named(self.place.person), new_message.text_content or "", person=True)
        await self.place.show_floor(self.name)

    @function_tool
    async def give_the_floor(self, context: RunContext[None], to: str) -> Agent:
        """Hand the floor to someone else here, who speaks next. Say what you have to say first.

        Args:
            to: Their name.
        """
        seat = self.place.seats.get(to)
        if seat is None or seat.name == self.name:
            raise ToolError(f"Give it to one of: {', '.join(name for name in self.place.seats if name != self.name)}.")
        self.passed = True
        return Speaker(seat, self.place)


def attach(session: AgentSession[None], place: Room) -> None:
    """Keep the transcript, and take the floor back when a speaker is done without passing it on."""

    @session.on("conversation_item_added")
    def added(event: ConversationItemAddedEvent) -> None:
        item, speaker = event.item, session.current_agent
        if isinstance(item, ChatMessage) and item.role == "assistant" and item.text_content and isinstance(speaker, Speaker):
            place.keep(speaker.name, item.text_content)

    @session.on("speech_created")
    def created(event: SpeechCreatedEvent) -> None:
        speaker = session.current_agent

        def done(handle: SpeechHandle) -> None:
            if event.source == "say" or handle.interrupted or handle.exception() is not None:
                return
            if not isinstance(speaker, Speaker) or speaker.passed:
                return
            # Whoever someone in the conversation is talking with keeps the floor, to hear them.
            if place.cast.kind == "round_table" and speaker.name != place.lead.name and place.person is None:
                session.update_agent(Speaker(place.lead, place))
            else:
                place.later(rest(session, place))

        event.speech_handle.add_done_callback(done)


async def rest(session: AgentSession[None], place: Room) -> None:
    """Nobody has the floor. A screening's episode goes on, from the start of the line it stopped in, unless someone is in
    the conversation, and whoever came in is welcomed."""
    if place.cast.kind == "screening":
        for line in place.cast.lines[place.line:]:
            if place.arrived or place.person is not None:
                break
            await place.show_floor(line.host)
            said = await session.say(line.text, audio=audio_frames_from_file(str(place.file.parent / line.file)),
                                     add_to_chat_ctx=False)
            if said.interrupted:
                return
            place.line += 1
    if place.arrived:
        session.update_agent(Speaker(place.lead, place))
    else:
        await place.show_floor(NOBODY)


def let_people_in(session: AgentSession[None], io: room_io.RoomIO, place: Room) -> None:
    """The people's button: a press tells the speakers who joined the conversation and listens to them until they press
    again or leave. The session listens to one person at a time, so whoever pressed last is the one."""

    async def join_in(data: rtc.RpcInvocationData) -> str:
        person = place.room.remote_participants.get(data.caller_identity)
        if person is None:
            raise rtc.RpcError(1, "You are not in the room.")
        place.person, place.stopped = person, Stopped.model_validate_json(data.payload)
        if place.cast.kind == "screening" and place.line < len(place.cast.lines):
            place.stopped = Stopped(line=place.line)
        place.arrived.pop(person.identity, None)
        await session.interrupt()
        await place.show_guest()
        if place.person is not person:
            return ""
        line, speaker = place.stopped.line, session.current_agent
        host = (place.cast.lines[line].host if line is not None and line < len(place.cast.lines)
                else speaker.name if isinstance(speaker, Speaker) else place.lead.name)
        session.clear_user_turn()
        io.set_participant(person.identity)
        session.input.set_audio_enabled(True)
        session.update_agent(Speaker(place.seats[host], place, (
            f"{named(person)} has just joined the conversation. Stop where you are, welcome them in a few words, by "
            "name if you have it, and ask what's on their mind.")))
        return ""

    async def step_out(identity: str) -> None:
        """The table goes on if nobody is talking, and so does an episode."""
        if place.person is None or place.person.identity != identity:
            return
        place.person = None
        session.input.set_audio_enabled(False)
        session.clear_user_turn()
        await place.show_guest()
        if place.cast.kind != "round_table":
            await session.interrupt()
            # Not waited for: the press is answered now, and the episode plays on.
            place.later(rest(session, place))
        elif session.current_speech is None or session.current_speech.interrupted:
            session.update_agent(Speaker(place.lead, place, "Go on."))

    async def stepped_out(data: rtc.RpcInvocationData) -> str:
        await step_out(data.caller_identity)
        return ""

    place.room.local_participant.register_rpc_method("join_in", join_in)
    place.room.local_participant.register_rpc_method("step_out", stepped_out)

    @place.room.on("participant_disconnected")
    def left(person: rtc.RemoteParticipant) -> None:
        place.arrived.pop(person.identity, None)
        place.later(step_out(person.identity))


server = AgentServer()


@server.rtc_session(agent_name=AGENT_NAME)
async def hold(ctx: JobContext) -> None:
    """Hold one room, until everyone has left it."""
    job = JobMetadata.model_validate_json(ctx.job.metadata)
    folder = Path(os.environ["RON_DEEP_RESEARCH_ARTIFACTS_DIR"]) / job.run / job.folder
    cast = Cast.model_validate_json((folder / cast_file(job.kind)).read_text(encoding="utf-8"))
    place = Room(ctx.room, cast, folder)
    session: AgentSession[None] = AgentSession(
        llm=build_llm(cast.model),
        stt=deepgram.STTv2(),
        # Flux hears when a person is done; LiveKit's own detection stops a speaker for a person, and not for an "uh-huh" or
        # a cough (https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/).
        turn_handling=TurnHandlingOptions(turn_detection="stt", interruption={"mode": "adaptive"}),
        # A citation is shown, not spoken; the first two are the SDK's own.
        tts_text_transforms=["filter_markdown", "filter_emoji", replace({f"[{name}]": "" for name in cast.evidence})],
    )
    attach(session, place)

    async def came_in(_: JobContext, person: rtc.RemoteParticipant) -> None:
        """Welcomed at the next pause, or now when nobody has the floor."""
        place.arrived[person.identity] = named(person)
        if place.floor == NOBODY and session.user_state != "speaking":
            place.later(rest(session, place))

    # A podcast's one listener comes in by pressing, which the hosts hear of.
    if cast.kind != "podcast":
        ctx.add_participant_entrypoint(came_in)
    # Connected first: a speaker shows that they have the floor as soon as the session starts.
    await ctx.connect()
    await session.start(
        Speaker(place.lead, place, "" if place.said else "Open the round table.", opens=cast.kind == "round_table"),
        room=ctx.room,
        # The room is everyone's, so one person leaving doesn't end it; when the table can't go on, the room closes and
        # the app offers to open it again.
        room_options=room_io.RoomOptions(text_input=False, close_on_disconnect=False, delete_room_on_close=True),
    )
    session.input.set_audio_enabled(False)
    let_people_in(session, session.room_io, place)
    if cast.kind != "round_table":
        await rest(session, place)


if __name__ == "__main__":
    cli.run_app(server)
