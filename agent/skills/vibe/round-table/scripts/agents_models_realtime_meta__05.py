from livekit.agents import Agent, AgentSession, function_tool
from livekit.plugins import meta


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions="You are a friendly voice assistant.")

    @function_tool
    async def lookup_weather(self, location: str) -> str:
        """Look up the current weather for a location."""
        return "sunny, 70 degrees"


session = AgentSession(
    llm=meta.realtime.RealtimeModel(),
)
await session.start(agent=Assistant(), room=ctx.room)

