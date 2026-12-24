from livekit.agents import AgentSession
from livekit.plugins import thunderphone

session = AgentSession(
    llm=thunderphone.RealtimeModel(model="bolt", voice="olivia"),
)

