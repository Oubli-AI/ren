from livekit.agents.beta.workflows import GetAddressTask
from livekit.agents import Agent, function_tool, RunContext
    
@function_tool()
async def collect_shipping_address(context: RunContext) -> str:
    """Collect the user's shipping address"""
    address_result = await GetAddressTask(
        chat_ctx=context.session.chat_ctx,
        extra_instructions="Emphasize that this is for shipping purposes and accuracy is important."
    )
    
    return f"Shipping address recorded: {address_result.address}"

