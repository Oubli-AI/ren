from livekit.agents import Agent, RunContext, function_tool

class Assistant(Agent):
    @function_tool()
    async def escalate_to_advanced_model(self, context: RunContext) -> str:
        """Switch to a more capable model for complex requests."""
        self.update_options(llm="openai/chat-latest")
        return "Switched to the advanced model."

