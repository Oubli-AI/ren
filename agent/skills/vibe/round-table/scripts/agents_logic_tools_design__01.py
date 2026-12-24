# Avoid: vague description, no parameter guidance, no return contract.
@function_tool
async def get_data(date: str) -> str:
    """Gets data."""
    ...

# Prefer: specific trigger, parameter formats, return shape, exclusion rule.
@function_tool
async def check_availability(date: str, party_size: int) -> str:
    """Check open reservation slots for a given date.

    Call this when the user asks about reservations. Don't call it
    until you have both the date and the party size.

    Args:
        date: Reservation date in YYYY-MM-DD format.
        party_size: Number of guests, between 1 and 12.

    Returns:
        A speech-ready summary of available times.
    """
    ...

