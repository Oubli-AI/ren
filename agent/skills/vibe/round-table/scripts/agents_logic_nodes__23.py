import asyncio
from collections.abc import AsyncIterable

from livekit.agents import Agent, FlushSentinel, ModelSettings, llm

async def llm_node(
    self,
    chat_ctx: llm.ChatContext,
    tools: list[llm.FunctionTool],
    model_settings: ModelSettings,
) -> AsyncIterable[llm.ChatChunk | FlushSentinel]:
    called_tools: list[llm.FunctionToolCall] = []
    has_text_message = False
    async for chunk in Agent.default.llm_node(self, chat_ctx, tools, model_settings):
        if isinstance(chunk, llm.ChatChunk) and chunk.delta:
            if chunk.delta.content:
                has_text_message = True
            if chunk.delta.tool_calls:
                called_tools.extend(chunk.delta.tool_calls)
        yield chunk

    # If the model only called get_weather (with no text of its own), speak a
    # filler phrase right away instead of waiting for the tool result.
    tool_names = [tool.name for tool in called_tools]
    if not has_text_message and "get_weather" in tool_names:
        yield "One moment while I look that up. "
        # Send the filler phrase to TTS immediately, ending the current
        # segment and starting a new one.
        yield FlushSentinel()

        # Simulate additional processing, then speak the rest.
        await asyncio.sleep(3)
        yield "Okay, I found what you were looking for. "

