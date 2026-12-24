from livekit.agents import Agent, RunContext, function_tool
from livekit.plugins import google


class MyAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful assistant.",
            llm=google.LLM(model="gemini-3-flash-preview"),
            tools=[google.tools.GoogleSearch()],
        )

    @function_tool()
    async def get_weather(self, context: RunContext, location: str) -> str:
        """Look up the current weather for a location.

        Args:
            location: The location to look up weather information for.
        """
        return f"The weather in {location} is sunny."

