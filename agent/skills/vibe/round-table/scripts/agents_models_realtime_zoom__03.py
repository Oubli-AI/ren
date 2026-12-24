from livekit.agents import AgentSession
from livekit.plugins import zoom_ai

session = AgentSession(
    llm=zoom_ai.realtime.RealtimeModel(voice="jenna"),
)

