from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="meta/muse-realtime-voice-1.0", voice="rain"),
)

