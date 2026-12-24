from livekit.agents import Agent
from livekit.plugins import openai

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are a helpful voice assistant for an online furniture store.",
            llm=openai.realtime.GPTLiveModel(delegation="client"),
        )

    async def on_enter(self) -> None:
        self.duplex_session.on("delegation_created", self._on_delegation)

    def _on_delegation(self, delegation: openai.realtime.GPTLiveDelegation) -> None:
        # the user's open turn is the newest part of the request
        answer = look_up_order(delegation.pending_transcript)
        self.duplex_session.append_commentary(answer, delegation_id=delegation.id)

