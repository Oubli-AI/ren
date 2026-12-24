from livekit.agents import Agent
from livekit.plugins import openai

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant.",
            llm=openai.realtime.GPTLiveModel(),
        )

    async def on_enter(self) -> None:
        # append_thinking is a GPT-Live method, not part of DuplexSession
        self.duplex_session.append_thinking("The caller is a Priority Plus member.")

