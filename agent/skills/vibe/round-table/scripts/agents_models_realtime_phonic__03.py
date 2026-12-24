from livekit.plugins import phonic

session = AgentSession(
   llm=phonic.realtime.RealtimeModel(voice="sabrina"),
)

