import asyncio
from livekit.agents.llm import ToolError

@function_tool
async def lookup_reservation_status(self, confirmation: str) -> str:
    """Look up the status of a reservation by its confirmation code."""
    try:
        async with asyncio.timeout(5):
            return await reservations_api.get_status(confirmation)
    except asyncio.TimeoutError as err:
        raise ToolError(
            "Reservation lookup is slow right now. Ask the user to try again in a moment."
        ) from err

