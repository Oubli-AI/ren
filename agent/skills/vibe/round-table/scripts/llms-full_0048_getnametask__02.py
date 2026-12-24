from livekit.agents.beta.workflows import GetNameTask
from livekit.agents import function_tool, RunContext

@function_tool()
async def collect_patient_name(context: RunContext) -> str:
    """Collect the patient's full name with spelling verification"""
    name_result = await GetNameTask(
        first_name=True,
        last_name=True,
        verify_spelling=True,
        chat_ctx=context.session.chat_ctx,
        extra_instructions="This is for a medical record, so accuracy is critical.",
    )
    return f"Patient name recorded: {name_result.first_name} {name_result.last_name}"

