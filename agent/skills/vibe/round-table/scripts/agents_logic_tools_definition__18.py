@function_tool()
async def place_order(
    self,
    context: RunContext,
    item: str,
    quantity: int,
) -> str:
    """Place an order for an item.

    Args:
        item: The item to order.
        quantity: The number of items to order.
    """
    # Prevent user speech from interrupting this tool mid-request
    context.disallow_interruptions()

    session = utils.http_context.http_session()
    async with session.post(
        "https://api.example.com/orders",
        json={"item": item, "quantity": quantity},
        headers={"Authorization": f"Bearer {os.environ['API_KEY']}"},
    ) as response:
        if response.status != 201:
            raise ToolError("Failed to place order. Please try again.")
        data = await response.json()
        return f"Order {data['order_id']} placed successfully."

