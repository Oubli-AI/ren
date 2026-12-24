@function_tool()
async def check_price(ctx: RunContext, item: str) -> str:
    """Look up an exact price. Blocks until the answer is confirmed.

    Args:
        item: The item to price.
    """
    # No ctx.update() call, so this tool blocks the conversation.
    # confirm_price is your own pricing lookup.
    return await confirm_price(item)

