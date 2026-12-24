from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="xai/grok-voice-3.0", voice="eve"),
)

