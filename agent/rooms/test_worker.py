"""The live rooms' turns, offline: LiveKit's own ``AgentSession`` with a scripted model, no room, no voices.

Run in the rooms' environment: ``python -m pytest agent/rooms -q``.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from livekit import rtc
from livekit.agents import AgentSession, TurnHandlingOptions, llm
from livekit.agents.types import APIConnectOptions
import pytest

from agent.rooms import worker
from agent.rooms.cast import FLOOR, GUEST, NOBODY, Cast, CastLine, RoomModel, Said, Seat, Transcript
from agent.rooms.worker import Room, Speaker, attach, build_llm, let_people_in, rest

MODEL = RoomModel(plugin="mistralai", model="mistral-5-flash", key_names=["MISTRAL_API_KEY"])


class Reply(llm.LLMStream):
    async def _run(self) -> None:
        assert isinstance(self._llm, Scripted)
        words, to = next(self._llm.script)
        self._llm.asked.append([(item.role, item.text_content or "") for item in self._chat_ctx.items
                                if isinstance(item, llm.ChatMessage)])
        calls = [] if to is None else [llm.FunctionToolCall(name="give_the_floor", arguments=f'{{"to": "{to}"}}',
                                                            call_id=f"call-{len(self._llm.asked)}")]
        self._event_ch.send_nowait(llm.ChatChunk(id="r", delta=llm.ChoiceDelta(role="assistant", content=words,
                                                                               tool_calls=calls)))


class Scripted(llm.LLM[str]):
    def __init__(self, *script: tuple[str, str | None]) -> None:
        super().__init__()
        self.script = iter(script)
        self.asked: list[list[tuple[str, str]]] = []

    def chat(self, *, chat_ctx: llm.ChatContext, tools: list[llm.Tool] | None = None,
             conn_options: APIConnectOptions = APIConnectOptions(), **kwargs: object) -> Reply:
        return Reply(self, chat_ctx=chat_ctx, tools=tools or [], conn_options=conn_options)


def cast(kind: str, *names: str) -> Cast:
    return Cast.model_validate({"kind": kind, "model": MODEL, "evidence": ["e1"],
                                "seats": [Seat(name=name, voice="flux-cole-en", instructions=f"You are {name}.")
                                          for name in names]})


@pytest.fixture(autouse=True)
def keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEEPGRAM_API_KEY", "test")


def place_for(cast_: Cast, folder: Path) -> tuple[Room, list[str]]:
    floor: list[str] = []
    room = MagicMock()

    async def set_attributes(attributes: dict[str, str]) -> None:
        floor.append(attributes[FLOOR] if FLOOR in attributes else f"guest {attributes[GUEST]}")

    room.local_participant.set_attributes = AsyncMock(side_effect=set_attributes)
    return Room(room, cast_, folder), floor


async def until(check: Callable[[], bool]) -> None:
    async with asyncio.timeout(10):
        while not check():
            await asyncio.sleep(0.01)


async def open_session(place: Room, model: Scripted, first: Speaker) -> AsyncIterator[AgentSession[None]]:
    session: AgentSession[None] = AgentSession(llm=model, vad=None,
                                               turn_handling=TurnHandlingOptions(turn_detection="stt"))
    attach(session, place)
    await session.start(first)
    yield session
    await session.aclose()


@pytest.mark.asyncio
async def test_the_table_hands_the_floor_round_and_the_moderator_takes_it_back(tmp_path: Path) -> None:
    place, floor = place_for(cast("round_table", "Mo", "Ana", "Ben"), tmp_path)
    model = Scripted(("Welcome.", "Ana"), ("Costs fall [e1].", "Ben"), ("I doubt it.", None), ("Any questions?", None))
    async for _ in open_session(place, model, Speaker(place.cast.seats[0], place)):
        await until(lambda: floor[-1:] == [NOBODY])
    assert [(said.speaker, said.text) for said in place.said] == [
        ("Mo", "Welcome."), ("Ana", "Costs fall [e1]."), ("Ben", "I doubt it."), ("Mo", "Any questions?")]
    assert floor == ["Mo", "Ana", "Ben", "Mo", NOBODY]
    # Each speaker has the conversation as they took part in it, by name.
    assert model.asked[1] == [("system", "You are Ana."), ("user", "Mo: Welcome.")]
    assert model.asked[3] == [("system", "You are Mo."), ("assistant", "Welcome."), ("user", "Ana: Costs fall [e1]."),
                              ("user", "Ben: I doubt it.")]
    assert Transcript.model_validate_json((tmp_path / "round_table.transcript.json").read_text()).said == place.said


class Button:
    """The people's button, pressed as the app does: the RPC methods the worker registers."""

    def __init__(self, session: AgentSession[None], place: Room, *names: str) -> None:
        people = {name.lower(): MagicMock(identity=name.lower()) for name in names}
        for name in names:
            people[name.lower()].name = name
        place.room.remote_participants = people
        self.io = MagicMock()
        let_people_in(session, self.io, place)
        self.methods = {call.args[0]: call.args[1] for call in place.room.local_participant.register_rpc_method.call_args_list}
        self.left = place.room.on.return_value.call_args.args[0]

    async def press(self, method: str, who: str, payload: str = "{}") -> None:
        await self.methods[method](MagicMock(caller_identity=who, payload=payload))


async def says(session: AgentSession[None], words: str) -> None:
    """As the session does with a finished turn: the speaker hears of it, then replies."""
    message = llm.ChatMessage(role="user", content=[words])
    await session.current_agent.on_user_turn_completed(llm.ChatContext.empty(), message)
    session.generate_reply(user_input=message)


@pytest.mark.asyncio
async def test_a_press_tells_the_host_who_was_talking_and_they_talk_until_the_person_goes_back(tmp_path: Path) -> None:
    show = cast("podcast", "Ana", "Ben")
    show.lines = [CastLine(host=host, text=host, file="x.mp3") for host in ["Ana", "Ben"]]
    place, floor = place_for(show, tmp_path)
    model = Scripted(("Hi Dana!", None), ("Ana knows that.", "Ana"), ("It is twelve.", None), ("Yes.", None))
    async for session in open_session(place, model, Speaker(place.lead, place, opens=False)):
        button = Button(session, place, "Dana")
        await button.press("join_in", "dana", '{"line": 1}')
        button.io.set_participant.assert_called_once_with("dana")
        await until(lambda: floor[-1:] == [NOBODY])
        await says(session, "How many?")
        await until(lambda: len(model.asked) == 3 and floor[-1:] == [NOBODY])
        await says(session, "Sure?")
        await until(lambda: len(model.asked) == 4 and floor[-1:] == [NOBODY])
        await button.press("step_out", "dana")
    assert floor == ["guest dana", "Ben", NOBODY, "Ben", "Ana", NOBODY, "Ana", NOBODY, f"guest {NOBODY}", NOBODY]
    told = model.asked[0][0][1]
    assert told.startswith("You are Ben.\n\nDana is in the conversation now") and "stopped the episode at line 2." in told
    assert model.asked[0][1] == ("system", "Dana has just joined the conversation. Stop where you are, welcome them in a few "
                                 "words, by name if you have it, and ask what's on their mind.")
    # The welcome is for that reply alone; whoever takes over still knows who is there.
    assert model.asked[1][1:] == [("assistant", "Hi Dana!"), ("user", "How many?")]
    assert "Dana is in the conversation now" in model.asked[2][0][1]
    assert model.asked[2][1:] == [("user", "Ben: Hi Dana!"), ("user", "Dana: How many?"), ("user", "Ben: Ana knows that.")]
    assert [(said.speaker, said.person) for said in place.said] == [
        ("Ben", False), ("Dana", True), ("Ben", False), ("Ana", False), ("Dana", True), ("Ana", False)]


def test_someone_who_gave_no_name_is_not_called_by_their_account() -> None:
    person = MagicMock(identity="default")
    person.name = ""
    assert worker.named(person) == "Someone"


@pytest.mark.asyncio
async def test_the_table_waits_for_who_joined_and_goes_on_when_they_leave(tmp_path: Path) -> None:
    place, floor = place_for(cast("round_table", "Mo", "Ana"), tmp_path)
    model = Scripted(("Hi Dana!", None), ("Hi Eve!", None), ("Costs fall.", None), ("Back to it.", None))
    async for session in open_session(place, model, Speaker(place.cast.seats[1], place, opens=False)):
        button = Button(session, place, "Dana", "Eve")
        await button.press("join_in", "dana")
        await until(lambda: floor[-1:] == [NOBODY])
        # Whoever pressed last is the one they listen to.
        await button.press("join_in", "eve")
        await until(lambda: len(model.asked) == 2 and floor[-1:] == [NOBODY])
        await button.press("step_out", "dana")
        await says(session, "And costs?")
        await until(lambda: len(model.asked) == 3 and floor[-1:] == [NOBODY])
        button.left(place.room.remote_participants["eve"])
        await until(lambda: len(model.asked) == 4 and floor[-1:] == [NOBODY])
    assert floor == ["guest dana", "Ana", NOBODY, "guest eve", "Ana", NOBODY, "Ana", NOBODY, f"guest {NOBODY}", "Mo", NOBODY]
    assert (model.asked[3][0], model.asked[3][-1]) == (("system", "You are Mo."), ("system", "Go on."))


@pytest.mark.asyncio
async def test_the_moderator_welcomes_whoever_came_in_at_the_next_pause(tmp_path: Path) -> None:
    place, floor = place_for(cast("round_table", "Mo", "Ana"), tmp_path)
    place.arrived = {"d": "Dana"}
    model = Scripted(("Welcome, Dana.", "Ana"), ("Costs fall.", None), ("Hello Eve and Sam.", None))
    async for _ in open_session(place, model, Speaker(place.lead, place, "Open the round table.")):
        await until(lambda: len(model.asked) == 1)
        place.arrived.update(e="Eve", s="Sam")
        await until(lambda: len(model.asked) == 3 and floor[-1:] == [NOBODY])
    assert [asked[-1] for asked in model.asked] == [
        ("system", "Open the round table. Dana just came into the room. Welcome them in a few words, by name if you have it."),
        ("user", "Mo: Welcome, Dana."),
        ("system", "Eve and Sam just came into the room. Welcome them in a few words, by name if you have it.")]


@pytest.mark.asyncio
async def test_a_screening_goes_on_from_the_line_it_stopped_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    played: list[str] = []

    def frames(path: str) -> AsyncIterator[rtc.AudioFrame]:
        async def one() -> AsyncIterator[rtc.AudioFrame]:
            played.append(Path(path).name)
            yield rtc.AudioFrame.create(24000, 1, 240)
        return one()

    monkeypatch.setattr(worker, "audio_frames_from_file", frames)
    show = cast("screening", "Ana", "Ben")
    show.lines = [CastLine(host=host, text=host, file=f"{number}.mp3") for number, host in enumerate(["Ana", "Ben", "Ana"])]
    place, floor = place_for(show, tmp_path)
    place.line = 1
    async for session in open_session(place, Scripted(("Twelve.", None)), Speaker(show.seats[0], place, opens=False)):
        session.generate_reply(user_input="How many?")
        await until(lambda: floor[-1:] == [NOBODY])
    assert floor == ["Ben", "Ana", NOBODY] and place.line == 3
    assert [said.text for said in place.said] == ["Twelve."]


@pytest.mark.asyncio
async def test_a_screening_welcomes_people_between_lines_and_waits_for_who_joined(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def frames(path: str) -> AsyncIterator[rtc.AudioFrame]:
        async def one() -> AsyncIterator[rtc.AudioFrame]:
            yield rtc.AudioFrame.create(24000, 1, 240)
        return one()

    monkeypatch.setattr(worker, "audio_frames_from_file", frames)
    show = cast("screening", "Ana", "Ben")
    show.lines = [CastLine(host="Ben", text="Ben", file="0.mp3")]
    place, floor = place_for(show, tmp_path)
    place.arrived = {"d": "Dana"}
    model = Scripted(("Hello Dana.", None), ("What is it?", None))
    async for session in open_session(place, model, Speaker(place.lead, place, opens=False)):
        button = Button(session, place, "Dana")
        await rest(session, place)
        await until(lambda: floor[-1:] == [NOBODY])
        assert floor == ["Ana", "Ben", NOBODY] and place.line == 1
        place.line = 0
        await button.press("join_in", "dana")
        await until(lambda: len(model.asked) == 2 and floor[-1:] == [NOBODY])
        assert place.line == 0
        await button.press("step_out", "dana")
        # The press is answered while the episode still plays.
        assert place.line == 0
        await until(lambda: place.line == 1 and floor[-1:] == [NOBODY])


@pytest.mark.asyncio
async def test_a_room_that_opens_again_goes_on_from_its_transcript(tmp_path: Path) -> None:
    (tmp_path / "round_table.transcript.json").write_text(
        Transcript(said=[Said(speaker="Mo", text="Welcome.", at=1.0), Said(speaker="Dana", text="Hi", at=2.0, person=True)])
        .model_dump_json())
    place, floor = place_for(cast("round_table", "Mo", "Ana"), tmp_path)
    model = Scripted(("Hello Dana.", None))
    async for _ in open_session(place, model, Speaker(place.cast.seats[0], place)):
        await until(lambda: floor[-1:] == [NOBODY])
    assert model.asked[0] == [("system", "You are Mo."), ("assistant", "Welcome."), ("user", "Dana: Hi")]


@pytest.mark.parametrize("model", [
    MODEL, RoomModel(plugin="google", model="gemini-4-flash", key_names=["K"]),
    RoomModel(plugin="anthropic", model="claude", key_names=["K"], max_tokens=128000),
    RoomModel(plugin="openai", model="gpt-5", key_names=["K"]),
    RoomModel(plugin="xai", model="grok-4.7", key_names=["K"]),
    RoomModel(plugin="deepseek", model="deepseek-chat", key_names=["K"]),
    RoomModel(plugin="openai", model="m", key_names=["K"], base_url="https://example.com/v1", max_tokens=64000),
])
def test_every_provider_has_its_model(model: RoomModel, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("K", "key")
    monkeypatch.setenv("MISTRAL_API_KEY", "key")
    assert build_llm(model).model == model.model
