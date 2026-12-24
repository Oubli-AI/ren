from livekit.agents import Agent, RunContext, function_tool


class TravelAgent(Agent):
    def __init__(self):
        super().__init__(instructions="You are a travel assistant.")

    @function_tool()
    async def book_flight(
        self, ctx: RunContext, origin: str, destination: str, date: str
    ) -> str:
        """Book a flight."""
        # Plays "Still searching..." once the session has been idle for 5 seconds.
        async with ctx.with_filler("Still searching, hang on a sec.", delay=5):
            return await book_flight_api(origin, destination, date)

