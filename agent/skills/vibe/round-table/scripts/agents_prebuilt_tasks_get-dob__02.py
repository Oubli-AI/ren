from livekit.agents.beta.workflows import GetDOBTask
from livekit.agents import function_tool, RunContext

@function_tool()
async def collect_birth_info(context: RunContext) -> str:
    """Collect the user's date and time of birth"""
    dob_result = await GetDOBTask(
        include_time=True,
        chat_ctx=context.session.chat_ctx,
    )
    result = f"Date of birth: {dob_result.date_of_birth}"
    if dob_result.time_of_birth:
        result += f", Time: {dob_result.time_of_birth}"
    return result

