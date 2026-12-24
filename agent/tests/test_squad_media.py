"""Squad's podcast and round table tools, with Deepgram's client replaced: nothing leaves the machine."""

from __future__ import annotations

from collections.abc import AsyncIterator
import json
from pathlib import Path
from typing import Any

import deepgram
import pytest
from strands.types.tools import AgentTool, ToolUse

from agent.api.core import podcast, round_table

HOSTS = [{"name": "Ana", "voice": "flux-sienna-en", "about": "Asks.", "character": "maya"},
         {"name": "Ben", "voice": "flux-cole-en", "about": "Explains.", "character": "kenji"}]


async def _call(tool: AgentTool, tool_input: dict[str, Any]) -> tuple[list[Any], str, str]:
    """The tool's progress, and its result's status and text."""
    use: ToolUse = {"toolUseId": "t1", "name": tool.tool_name, "input": tool_input}
    events = [event async for event in tool.stream(use, {})]
    result = json.loads(json.dumps(events[-1], default=lambda value: getattr(value, "tool_result", str(value))))
    result = result.get("tool_result", result)
    return events[:-1], result["status"], result["content"][0]["text"]


@pytest.fixture
def spoken(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    """Every line Deepgram was asked to speak, as (voice, words)."""
    lines: list[tuple[str, str]] = []

    class Audio:
        async def generate(self, *, model: str, text: str) -> AsyncIterator[bytes]:
            lines.append((model, text))
            yield f"[{model}:".encode()
            yield f"{text}]".encode()

    class Client:
        def __init__(self, **_kwargs: object) -> None:
            self.speak = self.v2 = self
            self.audio = Audio()

    monkeypatch.setattr(deepgram, "AsyncDeepgramClient", Client)
    return lines


@pytest.mark.asyncio
async def test_each_host_speaks_in_their_own_voice_and_only_changed_lines_are_recorded_again(
    tmp_path: Path, spoken: list[tuple[str, str]]
) -> None:
    tool = podcast.record_podcast_tool(tmp_path)
    script = {"title": "Tides", "hosts": HOSTS, "lines": [
        {"host": "Ana", "text": "Why twice a day?"}, {"host": "Ben", "text": "Two bulges."}],
        "evidence": [{"id": "e1", "claim": "The Moon pulls.", "source": "NOAA"}]}
    progress, status, text = await _call(tool, script)
    assert status == "success" and "Tides is recorded: 2 lines" in text and len(progress) >= 2
    assert spoken == [("flux-sienna-en", "Why twice a day?"), ("flux-cole-en", "Two bulges.")]
    episode = podcast.read_episode(tmp_path)
    assert episode is not None and [line.host for line in episode.lines] == ["Ana", "Ben"]
    # Each line is a file of its own, so playing can stop and start again at a line; the episode is the lines in a row.
    lines = [(tmp_path / podcast.FOLDER / line.file).read_bytes() for line in episode.lines]
    assert lines == [b"[flux-sienna-en:Why twice a day?]", b"[flux-cole-en:Two bulges.]"]
    assert (tmp_path / podcast.EPISODE_AUDIO).read_bytes() == b"".join(lines)

    script["lines"][1]["text"] = "Two bulges, one Moon."
    await _call(tool, script)
    assert spoken[2:] == [("flux-cole-en", "Two bulges, one Moon.")]


@pytest.mark.asyncio
@pytest.mark.parametrize(("change", "reason"), [
    ({"hosts": HOSTS[:1]}, "two or more people"),
    ({"hosts": [HOSTS[0], {**HOSTS[1], "voice": "flux-sienna-en"}]}, "a voice of their own"),
    ({"hosts": [HOSTS[0], {**HOSTS[1], "voice": "aura-2-thalia-en"}]}, "not one of the voices"),
    ({"hosts": [{**host, "character": "maya"} for host in HOSTS]}, "a different person on the stage"),
    ({"hosts": [HOSTS[0], {**HOSTS[1], "character": "fox"}]}, "a different person on the stage"),
    ({"hosts": [HOSTS[0], {**HOSTS[1], "character": ""}]}, "a different person on the stage"),
    ({"lines": [{"host": "Cy", "text": "Hello."}]}, "not one of the hosts"),
    ({"lines": []}, "no lines"),
])
async def test_a_script_that_cannot_be_recorded_says_why(
    tmp_path: Path, spoken: list[tuple[str, str]], change: dict[str, Any], reason: str
) -> None:
    script = {"title": "Tides", "hosts": HOSTS, "lines": [{"host": "Ana", "text": "Hi."}], "evidence": [], **change}
    _, status, text = await _call(podcast.record_podcast_tool(tmp_path), script)
    assert status == "error" and reason in text and spoken == []


@pytest.mark.asyncio
async def test_the_round_table_is_saved_with_its_positions_and_evidence(tmp_path: Path) -> None:
    table = {"topic": "Tidal power", "moderator": {"name": "Mo", "voice": "flux-heather-en", "about": "Keeps it fair.",
                                                     "character": "eleanor"},
             "experts": [{**HOSTS[0], "position": "Build it."}, {**HOSTS[1], "position": "Too costly."}],
             "questions": ["Is it worth it?"],
             "evidence": [{"id": "cost", "claim": "It costs more.", "source": "IEA", "url": "https://example.com"}]}
    tool = round_table.prepare_round_table_tool(tmp_path)
    _, status, _ = await _call(tool, table)
    saved = round_table.read_table(tmp_path)
    assert status == "success" and saved is not None
    assert [expert.position for expert in saved.experts] == ["Build it.", "Too costly."]
    for change, reason in (({"experts": table["experts"][:1]}, "two or more experts"),
                           ({"evidence": table["evidence"] * 2}, "its own id"),
                           ({"moderator": {**HOSTS[0], "name": "Mo"}}, "a voice of their own")):
        _, status, text = await _call(tool, {**table, **change})
        assert status == "error" and reason in text


def test_every_character_has_its_model_on_the_server() -> None:
    assert {path.stem for path in podcast.CHARACTER_FILES.glob("*.glb")} == set(podcast.CHARACTERS)
