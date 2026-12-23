"""The voices in Squad's live rooms: a round table's moderator and experts, and a podcast's hosts, who
answer questions and can play their episode in the room.

LiveKit Agents, as its docs write it (https://docs.livekit.io/agents/logic/agents-handoffs/): one ``AgentSession`` for the
room, one ``Agent`` with its own voice for each speaker, a tool that hands the floor to another speaker, and manual turns
(https://docs.livekit.io/agents/logic/turns/#manual) for the people, who press a button to speak. Deepgram Flux hears and
speaks. It dials out to LiveKit Cloud, so nothing on the server is opened for it. It runs in its own environment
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
    NotGivenOr, RunContext, SpeechCreatedEvent, ToolError, TurnHandlingOptions, cli, function_tool, room_io,
)
from livekit.agents.utils.audio import audio_frames_from_file
from livekit.agents.voice.transcription.text_transforms import replace
from livekit.agents.voice.speech_handle import SpeechHandle
from livekit.plugins import anthropic, deepgram, google, mistralai, openai
from openai.types import Reasoning, ReasoningEffort
from pydantic import TypeAdapter

from agent.rooms.cast import (
    AGENT_NAME, FLOOR, NOBODY, Cast, JobMetadata, RoomModel, Said, Seat, Stopped, Transcript, cast_file, transcript_file,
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


class Room:
    """What the speakers share: who sits here, what was said and which person is speaking."""

    def __init__(self, room: rtc.Room, cast: Cast, folder: Path) -> None:
        self.room = room
        self.cast = cast
        self.seats = {seat.name: seat for seat in cast.seats}
        self.file = folder / transcript_file(cast.kind)
        self.said: list[Said] = (Transcript.model_validate_json(self.file.read_text(encoding="utf-8")).said
                                 if self.file.is_file() else [])
        #: The person who pressed the button, until a speaker answers.
        self.person: rtc.RemoteParticipant | None = None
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

    def later(self, work: Coroutine[None, None, None]) -> None:
        task = asyncio.create_task(work)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    async def show_floor(self, name: str) -> None:
        await self.room.local_participant.set_attributes({FLOOR: name})


class Speaker(Agent):
    """One seat at the table, in its own voice."""

    def __init__(self, seat: Seat, room: Room, *, opens: bool = True) -> None:
        super().__init__(instructions=seat.instructions, tts=deepgram.TTSv2(model=seat.voice))
        self.name = seat.name
        self.place = room
        #: Whether they speak as soon as they have the floor; a person who is speaking has it first.
        self.opens = opens
        self.entered = asyncio.Event()
        self.passed = False

    async def on_enter(self) -> None:
        await self.update_chat_ctx(self.place.heard_by(self.name))
        self.entered.set()
        if self.opens and self.place.person is None:
            await self.speak(NOT_GIVEN if self.place.said else "Open the round table.")

    async def speak(self, instructions: NotGivenOr[str] = NOT_GIVEN) -> None:
        """Take a turn, on what was said last unless ``instructions`` say otherwise."""
        await self.place.show_floor(self.name)
        self.session.generate_reply(instructions=instructions)

    async def on_user_turn_completed(self, turn_ctx: ChatContext, new_message: ChatMessage) -> None:
        """Say who asked, and where in the episode, before this speaker answers."""
        person, words = self.place.person, new_message.text_content or ""
        name = "Someone" if person is None else person.name or person.identity
        self.place.person = None
        self.place.keep(name, words, person=True)
        line = self.place.stopped.line
        new_message.content = [f"{name}{'' if line is None else f' (stopped the episode at line {line + 1})'}: {words}"]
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
    lead = place.cast.seats[0]

    @session.on("conversation_item_added")
    def added(event: ConversationItemAddedEvent) -> None:
        item, speaker = event.item, session.current_agent
        if isinstance(item, ChatMessage) and item.role == "assistant" and item.text_content and isinstance(speaker, Speaker):
            place.keep(speaker.name, item.text_content)

    @session.on("speech_created")
    def created(event: SpeechCreatedEvent) -> None:
        speaker = session.current_agent

        def done(handle: SpeechHandle) -> None:
            if event.source == "say" or handle.interrupted or handle.exception() is not None or place.person is not None:
                return
            if not isinstance(speaker, Speaker) or speaker.passed:
                return
            if place.cast.kind == "round_table" and speaker.name != lead.name:
                session.update_agent(Speaker(lead, place))
            else:
                place.later(rest(session, place))

        event.speech_handle.add_done_callback(done)


async def rest(session: AgentSession[None], place: Room) -> None:
    """Nobody has the floor: a screening's episode goes on, from the start of the line it stopped in."""
    if place.cast.kind == "screening":
        for line in place.cast.lines[place.line:]:
            await place.show_floor(line.host)
            said = await session.say(line.text, audio=audio_frames_from_file(str(place.file.parent / line.file)),
                                     add_to_chat_ctx=False)
            if said.interrupted:
                return
            place.line += 1
    await place.show_floor(NOBODY)


def take_turns(session: AgentSession[None], io: room_io.RoomIO, place: Room) -> None:
    """The people's button: it stops whoever is speaking, listens to that person, and has the table answer."""

    async def carry_on() -> None:
        """Nothing was said: the table goes on, and an episode does on the user's screen."""
        place.person = None
        speaker = session.current_agent
        if place.cast.kind == "round_table" and isinstance(speaker, Speaker):
            await speaker.speak("Go on.")
        else:
            await rest(session, place)

    async def start_turn(data: rtc.RpcInvocationData) -> str:
        person = place.room.remote_participants.get(data.caller_identity)
        if person is None or place.person is not None:
            raise rtc.RpcError(1, "Someone else is speaking.")
        place.person, place.stopped = person, Stopped.model_validate_json(data.payload)
        if place.cast.kind == "screening" and place.line < len(place.cast.lines):
            place.stopped = Stopped(line=place.line)
        await session.interrupt()
        await place.show_floor(person.identity)
        line, speaker = place.stopped.line, session.current_agent
        host = place.cast.lines[line].host if line is not None and line < len(place.cast.lines) else None
        if host is not None and isinstance(speaker, Speaker) and speaker.name != host:
            answers = Speaker(place.seats[host], place, opens=False)
            session.update_agent(answers)
            await answers.entered.wait()
        session.clear_user_turn()
        io.set_participant(person.identity)
        session.input.set_audio_enabled(True)
        return ""

    async def end_turn(data: rtc.RpcInvocationData) -> str:
        if place.person is None or place.person.identity != data.caller_identity:
            return ""
        session.input.set_audio_enabled(False)
        words = await session.commit_user_turn()
        if not words.strip():
            await carry_on()
        return words

    place.room.local_participant.register_rpc_method("start_turn", start_turn)
    place.room.local_participant.register_rpc_method("end_turn", end_turn)

    @place.room.on("participant_disconnected")
    def left(person: rtc.RemoteParticipant) -> None:
        if place.person is not None and place.person.identity == person.identity:
            session.input.set_audio_enabled(False)
            session.clear_user_turn()
            place.later(carry_on())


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
        vad=None,
        turn_handling=TurnHandlingOptions(turn_detection="manual"),
        # A citation is shown, not spoken; the first two are the SDK's own.
        tts_text_transforms=["filter_markdown", "filter_emoji", replace({f"[{name}]": "" for name in cast.evidence})],
    )
    attach(session, place)
    # Connected first: a speaker shows that they have the floor as soon as the session starts.
    await ctx.connect()
    await session.start(
        Speaker(cast.seats[0], place, opens=cast.kind == "round_table"),
        room=ctx.room,
        # The room is everyone's, so one person leaving doesn't end it; when the table can't go on, the room closes and
        # the app offers to open it again.
        room_options=room_io.RoomOptions(text_input=False, close_on_disconnect=False, delete_room_on_close=True),
    )
    session.input.set_audio_enabled(False)
    take_turns(session, session.room_io, place)
    if cast.kind != "round_table":
        await rest(session, place)


if __name__ == "__main__":
    cli.run_app(server)
