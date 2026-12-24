@function_tool
async def find_alternative_times(
    self,
    run_ctx: RunContext,
    date: str,
    party_size: int,
) -> str:
    """Find available reservation times on a given date when the user's first choice is full."""
    run_ctx.session.say("Let me see what else is open.")
    result = await reservations_api.search_times(date, party_size)
    return result.speech_summary

