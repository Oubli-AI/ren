from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="google/gemini-4-live"),
)

