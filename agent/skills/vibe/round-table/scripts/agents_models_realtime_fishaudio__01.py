from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="fishaudio/realtime-1-mini"),
)

