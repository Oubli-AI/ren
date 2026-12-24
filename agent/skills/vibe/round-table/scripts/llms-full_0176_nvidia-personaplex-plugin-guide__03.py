from livekit.plugins import nvidia

session = AgentSession(
    llm=nvidia.realtime.RealtimeModel(
        text_prompt="You are a helpful voice AI assistant.",
    ),
)

