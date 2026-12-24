from livekit.agents import Agent, ChatContext

def prior_conversation() -> ChatContext:
    chat_ctx = ChatContext.empty()
    chat_ctx.add_message(role="user", content="Hi, I ordered a standing desk last week.")
    chat_ctx.add_message(
        role="assistant", content="Thanks for calling. I have your order A1042 on file."
    )
    return chat_ctx

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant for an online furniture store.",
            chat_ctx=prior_conversation(),
        )

