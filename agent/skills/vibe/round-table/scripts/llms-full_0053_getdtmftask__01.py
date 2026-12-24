from livekit.agents.beta.workflows.dtmf_inputs import GetDtmfTask
from livekit.agents import Agent, function_tool, RunContext

class PhoneAgent(Agent):
    @function_tool()
    async def ask_for_phone_number(self, context: RunContext) -> str:
        """Ask user to provide a phone number."""
        result = await GetDtmfTask(
            num_digits=10,
            chat_ctx=context.session.chat_ctx.copy(
                exclude_instructions=True, 
                exclude_function_call=True
            ),
            ask_for_confirmation=True,
            extra_instructions=(
                "Let the caller know you'll record their 10-digit phone number "
                "and that they can speak or dial it, then capture the digits."
            ),
        )
        
        return f"User's phone number is {result.user_input}"

