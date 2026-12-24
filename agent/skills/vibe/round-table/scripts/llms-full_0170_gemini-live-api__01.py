from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="google/gemini-3.8-live", voice="Puck"),
)

