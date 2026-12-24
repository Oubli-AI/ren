from livekit.agents.beta.workflows import GetPhoneNumberTask
from livekit.agents import function_tool, RunContext

@function_tool()
async def collect_callback_number(context: RunContext) -> str:
    """Collect a callback phone number from the user"""
    phone_result = await GetPhoneNumberTask(
        chat_ctx=context.session.chat_ctx,
        extra_instructions="Ask for a number where we can reach them during business hours.",
    )
    return f"Callback number recorded: {phone_result.phone_number}"

