from livekit.plugins import ultravox

session = AgentSession(
   llm=ultravox.realtime.RealtimeModel(),
)

