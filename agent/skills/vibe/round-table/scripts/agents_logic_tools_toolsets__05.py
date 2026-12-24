from livekit.agents import Agent, RunContext, function_tool
from livekit.agents.beta.toolsets import ToolProxyToolset
from livekit.agents.llm import Toolset

class WeatherToolset(Toolset):
    def __init__(self):
        super().__init__(id="weather")

    @function_tool()
    async def get_weather(self, context: RunContext, location: str) -> str:
        """Get current weather for a location."""
        return f"Sunny, 72F in {location}"

class FlightToolset(Toolset):
    def __init__(self):
        super().__init__(id="flights")

    @function_tool()
    async def search_flights(self, context: RunContext, origin: str, destination: str) -> str:
        """Search for available flights."""
        return f"Found 3 flights from {origin} to {destination}"

@function_tool()
async def convert_currency(context: RunContext, amount: float, code: str) -> str:
    """Convert an amount to the given currency code."""
    return f"{amount} converted to {code}"

class TravelAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="You are a travel planning assistant. Use tool_search to find the right tools.",
            tools=[
                ToolProxyToolset(
                    id="travel_tools",
                    tools=[
                        WeatherToolset(),
                        FlightToolset(),
                        convert_currency,
                    ],
                    max_results=3,
                )
            ],
        )

