from livekit.plugins import elevenlabs

session = AgentSession(
   stt=elevenlabs.STT(
      model="scribe_v2_realtime",
   ),
   # ... llm, tts, etc.
)

