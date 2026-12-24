from livekit.agents.llm import ChatContext, ChatMessage, StopResponse

class MyAgent(Agent):
    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage
    ) -> None:
        if not new_message.text_content:
            raise StopResponse()

