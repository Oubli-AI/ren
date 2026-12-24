import asyncio
from typing import Literal

from livekit.agents import Agent, AgentSession, RunContext, function_tool
from livekit.agents.llm import ToolError


class ReservationAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You take restaurant reservations. Confirm the date, time, "
                "and party size with the user before booking. Always read "
                "the details back before calling book_reservation."
            ),
        )

    @function_tool
    async def check_availability(
        self,
        date: str,
        party_size: int,
        meal: Literal["lunch", "dinner"],
    ) -> str:
        """Check open reservation slots for a given date and meal.

        Call this when the user asks about availability. Don't call it
        until you have the date, party size, and meal (must be "lunch"
        or "dinner").

        Args:
            date: Reservation date in YYYY-MM-DD format.
            party_size: Number of guests, between 1 and 12.
            meal: Either "lunch" or "dinner".

        Returns:
            A speech-ready summary of available times.
        """
        try:
            async with asyncio.timeout(5):
                slots = await reservations_api.check(date, party_size, meal)
        except asyncio.TimeoutError as err:
            raise ToolError(
                "Availability lookup is slow. Ask the user to try again in a moment."
            ) from err
        if not slots:
            return f"No {meal} availability on {date} for a party of {party_size}."
        return f"{len(slots)} {meal} slots open on {date}: {', '.join(slots)}."

    @function_tool
    async def find_alternatives(
        self,
        run_ctx: RunContext,
        date: str,
        party_size: int,
    ) -> str:
        """Find nearby dates with availability when the requested date is full."""
        run_ctx.session.say("Let me check what else is open.")
        try:
            async with asyncio.timeout(8):
                result = await reservations_api.search_nearby(date, party_size)
        except asyncio.TimeoutError as err:
            raise ToolError(
                "Alternative search is slow. Ask the user to try again."
            ) from err
        return result.speech_summary

    @function_tool
    async def book_reservation(
        self,
        run_ctx: RunContext,
        date: str,
        time: str,
        party_size: int,
        read_back: bool,
    ) -> str:
        """Book a reservation. Only call after reading the details back to the user.

        Args:
            date: Reservation date in YYYY-MM-DD format.
            time: Reservation time in 24-hour HH:MM format.
            party_size: Number of guests, between 1 and 12.
            read_back: Set to True only after you have read the date, time,
                and party size back to the user and they have confirmed.
        """
        if not read_back:
            return (
                "Read the date, time, and party size back to the user first, "
                "then call this tool again."
            )
        run_ctx.disallow_interruptions()
        booking = await reservations_api.book(date, time, party_size)
        return (
            f"Booked for {party_size} on {date} at {time}. "
            f"Confirmation #{booking.code}."
        )


session = AgentSession(
    stt=...,
    llm=...,
    tts=...,
    max_tool_steps=5,
)

