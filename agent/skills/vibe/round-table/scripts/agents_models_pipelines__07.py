from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.DuplexModel(model="openai/gpt-live-1", voice="marin"),
)

