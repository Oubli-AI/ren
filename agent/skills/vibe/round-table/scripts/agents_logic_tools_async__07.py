from livekit.agents import Agent, RunContext, function_tool
from livekit.agents.beta.workflows import GetEmailTask, WorkflowInstructions


class TravelAgent(Agent):
    def __init__(self):
        super().__init__(instructions="You are a travel assistant.")
        self._user_email: str | None = None

    @function_tool()
    async def book_flight(
        self, ctx: RunContext, origin: str, destination: str, date: str
    ) -> str:
        """Book a flight."""
        await ctx.update(
            f"Searching flights from {origin} to {destination} on {date}. "
            "This will take a couple of minutes."
        )
        flights = await search_flights(origin, destination, date)

        # Collect the email before confirming. foreground() ensures the
        # email task doesn't collide with the agent's other speech.
        if self._user_email is None:
            async with ctx.foreground():
                result = await GetEmailTask(
                    chat_ctx=self.chat_ctx,
                    instructions=WorkflowInstructions(
                        extra="Tell the user you need their email to confirm the booking."
                    ),
                )
            self._user_email = result.email_address

        booking = await confirm_booking(flights[0], email=self._user_email)
        return f"Booked! Confirmation number: {booking.id}"

