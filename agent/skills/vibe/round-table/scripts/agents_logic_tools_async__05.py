from livekit.agents import Agent, RunContext, function_tool


class TravelAgent(Agent):
    def __init__(self):
        super().__init__(instructions="You are a travel assistant.")

    @function_tool()
    async def book_flight(
        self, ctx: RunContext, origin: str, destination: str, date: str
    ) -> str:
        """Book a flight."""
        # One real update. The LLM voices a natural intro to the user.
        await ctx.update(
            f"Searching flights from {origin} to {destination} on {date}. "
            "This will take a couple of minutes."
        )

        # Phase 1: searching. Single acoustic filler if the user stays quiet for 5s.
        async with ctx.with_filler("Still searching, hang on a sec.", delay=5):
            flights = await search_flights(origin, destination, date)

        # Phase 2: confirming. Rotating fillers, up to 3 plays with 10s between them.
        followups = [
            "Almost there, just confirming.",
            "Still working on it, won't be long.",
            "Hang tight, almost done.",
        ]
        async with ctx.with_filler(
            lambda step: followups[step], delay=5, interval=10, max_steps=len(followups)
        ):
            booking = await confirm_booking(flights[0])

        # The final return is voiced as a follow-up reply when the agent is
        # next idle. No extra ctx.update() needed.
        return f"Booked! Confirmation number: {booking.id}"

