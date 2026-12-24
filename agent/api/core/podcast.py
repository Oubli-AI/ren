"""Squad's podcast: an agent writes the script, and Deepgram Flux TTS speaks it, one voice per host.

Custom tool: Strands has no speech tool, and Deepgram's MCP server is for asking questions about Deepgram's docs. It
calls Deepgram's own Python SDK, ``speak.v2.audio.generate`` (Flux TTS batch,
https://developers.deepgram.com/docs/flux-tts/batch), once for each line. Each line is its own file, so the player
can stop for the user's question and pick the script up from the start of the line it stopped in, exactly as written;
``episode.mp3`` is the lines in a row, for downloading.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
import hashlib
from pathlib import Path
from typing import Final

from pydantic import BaseModel, Field
from strands import tool
from strands.types.tools import AgentTool

from agent.api.core import config as app_config
from agent.api.core.formation import JsonDict

FOLDER: Final[str] = "podcast"
EPISODE_JSON: Final[str] = f"{FOLDER}/episode.json"
EPISODE_AUDIO: Final[str] = f"{FOLDER}/episode.mp3"
#: Deepgram's limit for one request (https://developers.deepgram.com/reference/text-to-speech/speak-flux).
LINE_MAX: Final[int] = 2000

#: Flux TTS's featured voices (https://developers.deepgram.com/docs/flux-tts/voices): accent and gender, by model.
VOICES: Final[dict[str, str]] = {
    "flux-sienna-en": "American, female", "flux-jordan-en": "American, male", "flux-jess-en": "American, female",
    "flux-warren-en": "British, male", "flux-heather-en": "American, female", "flux-cole-en": "American, male",
    "flux-hannah-en": "American, female", "flux-cliff-en": "American, male", "flux-sean-en": "British, male",
    "flux-florence-en": "British, female", "flux-sasha-en": "American (AAVE), female",
    "flux-ross-en": "Australian, male", "flux-tegan-en": "Australian, female", "flux-kai-en": "Singaporean, male",
    "flux-maeve-en": "Irish, female", "flux-rohan-en": "Indian, male",
}
VOICE_LIST: Final[str] = "; ".join(f"{model} ({about})" for model, about in VOICES.items())

#: The people on the stage, by name: Talking Avatar's (https://www.npmjs.com/package/@interviewflowai/talking-avatar).
CHARACTERS: Final[dict[str, str]] = {
    "arjun": "a man with a dark beard", "eleanor": "an older woman with grey hair and glasses",
    "freya": "a woman with red hair", "kenji": "a man with black hair and glasses",
    "maya": "a woman with wavy brown hair", "omar": "a man with a grey and black beard",
    "sofia": "a woman with a dark ponytail", "zuri": "a woman with curly black hair",
}
CHARACTER_FILES: Final[Path] = app_config.REPO_ROOT / "agent" / "assets" / "characters"
CHARACTER_LIST: Final[str] = "; ".join(f"{name} ({about})" for name, about in CHARACTERS.items())

PODCAST_NOTE: Final[str] = (
    "Write a podcast episode with two or more hosts from the checked research, and record it with `record_podcast`. "
    "The hosts talk with each other the way people do: they ask, react, disagree and explain, and every fact is one the "
    "research supports. Write only the words they say. Oubli plays the episode, and the user can stop it to ask the "
    "hosts something."
)


class Speaker(BaseModel):
    """Someone with a voice of their own."""

    name: str = Field(min_length=1)
    voice: str = Field(description=f"A voice no one else here has: {VOICE_LIST}.")
    about: str = Field(description="Who they are, what they know and how they talk. They answer the user's questions as "
                                   "this person.")
    #: Empty in what was made before the characters, and for a ninth speaker.
    character: str = Field("", description="How they look on the stage, a person no one else here is and who suits their "
                                           f"voice: {CHARACTER_LIST}.")


class Evidence(BaseModel):
    """One checked finding a speaker can point to."""

    id: str = Field(pattern=r"^[A-Za-z0-9_-]+$", description="A short name no other finding here has.")
    claim: str = Field(description="What the source shows.")
    source: str = Field(description="The source's title.")
    url: str = Field("", description="The source's address.")


class Line(BaseModel):
    host: str = Field(description="The host who says it, by name.")
    text: str = Field(min_length=1, max_length=LINE_MAX, description="The words, as spoken.")


class Script(BaseModel):
    title: str = Field(min_length=1)
    hosts: list[Speaker]
    lines: list[Line]
    evidence: list[Evidence]


class RecordedLine(Line):
    #: The line's audio, beside episode.json.
    file: str


class Episode(BaseModel):
    title: str
    hosts: list[Speaker]
    lines: list[RecordedLine]
    evidence: list[Evidence]


def cast_problem(speakers: list[Speaker], evidence: list[Evidence]) -> str | None:
    """Why these people can't talk with each other, in words the agent can act on."""
    unknown = next((speaker.voice for speaker in speakers if speaker.voice not in VOICES), None)
    if unknown is not None:
        return f"{unknown!r} is not one of the voices: {VOICE_LIST}."
    if len(speakers) < 2 or len({speaker.name for speaker in speakers}) != len(speakers):
        return "There are two or more people, each with their own name."
    if len({speaker.voice for speaker in speakers}) != len(speakers):
        return "Everyone needs a voice of their own."
    characters = [speaker.character for speaker in speakers if speaker.character]
    if (len(characters) < min(len(speakers), len(CHARACTERS)) or not CHARACTERS.keys() >= set(characters)
            or len(set(characters)) != len(characters)):
        return f"Everyone is a different person on the stage: {CHARACTER_LIST}."
    if len({item.id for item in evidence}) != len(evidence):
        return "Every piece of evidence needs its own id."
    return None


def read_episode(workspace: Path) -> Episode | None:
    path = workspace / EPISODE_JSON
    return Episode.model_validate_json(path.read_text(encoding="utf-8")) if path.is_file() else None


def record_podcast_tool(workspace: Path, saved: Callable[[str], Awaitable[str]] | None = None) -> AgentTool:
    """``record_podcast``, saving into one run's workspace; ``saved`` gets the episode's title once it is, and what it
    returns ends the result."""

    @tool
    async def record_podcast(
        title: str, hosts: list[Speaker], lines: list[Line], evidence: list[Evidence],
    ) -> AsyncIterator[JsonDict]:
        """Record the podcast's script, each host in their own voice, and save the episode.

        To change an episode, call it again with the whole script: only the lines that changed are recorded again.

        Args:
            title: The episode's title.
            hosts: Two or more people, each with a voice of their own.
            lines: The whole episode, in order.
            evidence: The checked findings the hosts answer the user's questions from: those behind the script, and what
                didn't make it in.
        """
        from deepgram import AsyncDeepgramClient

        script = Script.model_validate({"title": title, "hosts": hosts, "lines": lines, "evidence": evidence})
        voices = {host.name: host.voice for host in script.hosts}
        problem = cast_problem(script.hosts, script.evidence)
        stranger = next((line.host for line in script.lines if line.host not in voices), None)
        if problem is None and stranger is not None:
            problem = f"{stranger!r} has a line but is not one of the hosts."
        if problem is None and not script.lines:
            problem = "The script has no lines."
        if problem is not None:
            raise ValueError(problem)
        client = AsyncDeepgramClient(api_key=app_config.DEEPGRAM_API_KEY)
        folder = workspace / FOLDER
        (folder / "lines").mkdir(parents=True, exist_ok=True)
        recorded: list[RecordedLine] = []
        for number, line in enumerate(script.lines, start=1):
            yield {"line": number, "of": len(script.lines), "host": line.host}
            voice = voices[line.host]
            name = f"lines/{hashlib.sha256(f'{voice}\n{line.text}'.encode()).hexdigest()[:16]}.mp3"
            if not (folder / name).is_file():
                audio = b"".join([chunk async for chunk in client.speak.v2.audio.generate(model=voice, text=line.text)])
                (folder / name).write_bytes(audio)
            recorded.append(RecordedLine(host=line.host, text=line.text, file=name))
        episode = Episode(title=script.title, hosts=script.hosts, lines=recorded, evidence=script.evidence)
        (workspace / EPISODE_JSON).write_text(episode.model_dump_json(indent=1), encoding="utf-8")
        # MP3 is a stream of frames, so the lines in a row are one MP3.
        (workspace / EPISODE_AUDIO).write_bytes(b"".join((folder / line.file).read_bytes() for line in recorded))
        kept = "" if saved is None else " " + await saved(script.title)
        yield {"status": "success", "content": [
            {"text": f"{script.title} is recorded: {len(recorded)} lines, in {workspace / EPISODE_AUDIO}.{kept}"}]}

    return record_podcast
