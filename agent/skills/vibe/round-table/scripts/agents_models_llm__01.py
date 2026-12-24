from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.LLM(model="google/gemma-4-31b-it"),
)

