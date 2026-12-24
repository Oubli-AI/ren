from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.GeminiLiveDuplexModel(model="google/gemini-live-duplex-1", voice="Kore"),
)

