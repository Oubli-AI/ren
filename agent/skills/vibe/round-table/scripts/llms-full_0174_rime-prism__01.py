from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.RealtimeModel(model="rime/prism"),
)

