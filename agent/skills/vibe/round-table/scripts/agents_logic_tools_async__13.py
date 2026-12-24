from livekit.agents import AgentSession, RunContext, function_tool
from livekit.agents.llm.async_toolset import AsyncToolset


@function_tool()
async def book_flight(ctx: RunContext, origin: str, destination: str, date: str) -> str:
    return ""  # implementation


session = AgentSession(
    # ... stt, llm, tts, etc.
    tools=[AsyncToolset(id="booking", tools=[book_flight])],
)

