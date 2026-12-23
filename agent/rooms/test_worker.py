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
from agent.rooms.cast import FLOOR, NOBODY, Cast, CastLine, RoomModel, Said, Seat, Transcript
from agent.rooms.worker import Room, Speaker, attach, build_llm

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
        floor.append(attributes[FLOOR])

    room.local_participant.set_attributes = AsyncMock(side_effect=set_attributes)
    return Room(room, cast_, folder), floor


async def until(check: Callable[[], bool]) -> None:
    async with asyncio.timeout(10):
        while not check():
            await asyncio.sleep(0.01)


async def open_session(place: Room, model: Scripted, first: Speaker) -> AsyncIterator[AgentSession[None]]:
    session: AgentSession[None] = AgentSession(llm=model, vad=None,
                                               turn_handling=TurnHandlingOptions(turn_detection="manual"))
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


@pytest.mark.asyncio
async def test_a_person_is_answered_and_a_host_can_pass_the_question_on(tmp_path: Path) -> None:
    place, floor = place_for(cast("podcast", "Ana", "Ben"), tmp_path)
    place.stopped.line = 4
    person = MagicMock(identity="u1")
    person.name = "Dana"
    place.person = person
    model = Scripted(("Ben knows that.", "Ben"), ("It is twelve.", None))
    async for session in open_session(place, model, Speaker(place.cast.seats[0], place, opens=False)):
        assert not model.asked
        # As the session does with a committed turn: the speaker hears of it, then replies.
        words = llm.ChatMessage(role="user", content=["How many?"])
        await session.current_agent.on_user_turn_completed(llm.ChatContext.empty(), words)
        session.generate_reply(user_input=words)
        await until(lambda: floor[-1:] == [NOBODY])
    assert [(said.speaker, said.person) for said in place.said] == [("Dana", True), ("Ana", False), ("Ben", False)]
    assert floor == ["Ana", "Ben", NOBODY]
    assert model.asked[0][-1] == ("user", "Dana (stopped the episode at line 5): How many?")
    assert model.asked[1][1:] == [("user", "Dana: How many?"), ("user", "Ana: Ben knows that.")]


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
