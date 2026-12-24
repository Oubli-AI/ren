@function_tool
async def confirm_reservation(
    self,
    date: str,
    time: str,
    party_size: int,
    read_back: bool,
) -> str:
    """Book the reservation. Only call this after reading the details back to the user.

    Args:
        date: Reservation date in YYYY-MM-DD format.
        time: Reservation time in 24-hour HH:MM format.
        party_size: Number of guests, between 1 and 12.
        read_back: Set to True only after you have read the date, time,
            and party size back to the user and they have confirmed.
    """
    if not read_back:
        return "Read the date, time, and party size back to the user first, then call this tool again."
    booking = await reservations_api.book(date, time, party_size)
    return f"Booked. Confirmation code is {booking.confirmation}."

