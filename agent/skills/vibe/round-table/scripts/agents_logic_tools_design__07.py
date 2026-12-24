from livekit.agents.llm import ToolError

@function_tool
async def lookup_reservation(self, confirmation: str) -> str:
    """Look up a reservation by its confirmation code."""
    reservation = await reservations_api.get(confirmation)
    if reservation is None:
        raise ToolError(
            "No reservation matches that confirmation code. "
            "Ask the user to double-check the code or look in their email."
        )
    return f"Reservation #{reservation.id} for {reservation.party_size} on {reservation.date} at {reservation.time}."

