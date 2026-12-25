"""Oubli's image describer for pictures a tool returns to a model that can't read them (``ToolResultPictures``).

Offline: a scripted lead model and a stand-in for the media model, no paid model call.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from strands import Agent, tool
from strands.models.model import Model
from strands.vended_plugins.context_offloader import ContextOffloader, InMemoryStorage

from agent.api.core import media_understanding
from agent.api.core.media_understanding import Media, ToolResultPictures

PICTURE = b"\x89PNG\r\n\x1a\n" + b"\0" * 40_000


class ScreenshotThenText(Model):
    """Scripted lead model: calls ``screenshot`` once, then answers."""

    def __init__(self) -> None:
        self.config: dict[str, Any] = {}

    def update_config(self, **config: Any) -> None:
        self.config.update(config)

    def get_config(self) -> dict[str, Any]:
        return {"model_id": "scripted", "stateful": False}

    async def structured_output(self, *args: Any, **kwargs: Any):  # type: ignore[override]
        raise NotImplementedError
        yield {}

    async def stream(self, messages: list[dict[str, Any]], *_: Any, **__: Any):
        done = any("toolResult" in block for message in messages for block in message["content"])
        yield {"messageStart": {"role": "assistant"}}
        if done:
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "Seen."}}}
        else:
            yield {"contentBlockStart": {"contentBlockIndex": 0, "start": {"toolUse": {"toolUseId": "t1", "name": "screenshot"}}}}
            yield {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolUse": {"input": json.dumps({})}}}}
        yield {"contentBlockStop": {"contentBlockIndex": 0}}
        yield {"messageStop": {"stopReason": "end_turn" if done else "tool_use"}}


@tool
def screenshot() -> dict[str, Any]:
    """A screenshot of the page."""
    return {"status": "success", "content": [{"image": {"format": "png", "source": {"bytes": PICTURE}}}]}


@tool
def page_text() -> str:
    """The page's text."""
    return "Paris, live"


def _tool_result(agent: Agent) -> dict[str, Any]:
    return next(block["toolResult"] for message in agent.messages for block in message["content"] if "toolResult" in block)


@pytest.fixture
def described(monkeypatch: pytest.MonkeyPatch) -> list[Media]:
    seen: list[Media] = []

    async def describe(media: Media, question: str = "") -> str:
        seen.append(media)
        return "A street in Paris; the sign reads 'Rue de Rivoli'."

    monkeypatch.setattr(media_understanding, "describe_media", describe)
    return seen


def test_a_tool_picture_is_described_beside_the_picture_before_the_offloader(described: list[Media]) -> None:
    agent = Agent(model=ScreenshotThenText(), tools=[screenshot], hooks=[ToolResultPictures()],
                  plugins=[ContextOffloader(storage=InMemoryStorage())], callback_handler=None)

    agent("Show me Paris")

    content = _tool_result(agent)["content"]
    assert "Rue de Rivoli" in content[0]["text"]
    assert described[0].images[0][1] == PICTURE
    # The picture itself is kept: the offloader stored it and left a reference after the description.
    assert len(content) > 1


def test_a_result_without_pictures_is_left_alone(described: list[Media]) -> None:
    model = ScreenshotThenText()
    agent = Agent(model=model, tools=[page_text], hooks=[ToolResultPictures()], callback_handler=None)
    agent.tool.page_text()

    assert described == []
