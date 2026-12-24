@function_tool()
async def process_order(self, context: RunContext, order_id: str):
    """Process an order and notify the user."""

    # Generate speech and await it
    await self.session.generate_reply(
        instructions=f"Processing order {order_id}. This may take a moment."
    )

    # Now perform the actual order processing
    result = await process_order_internal(order_id)
    return result

