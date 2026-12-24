from livekit.agents import AgentSession
from livekit.plugins import google

session = AgentSession(
    llm=google.realtime.GeminiLiveDuplexModel(voice="Kore"),
)

