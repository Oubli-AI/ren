from livekit.agents import AgentSession
from livekit.plugins import thunderphone

session = AgentSession(
    llm=thunderphone.RealtimeModel(agent_id=12),
)

