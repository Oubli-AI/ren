from livekit.plugins import cartesia

session = AgentSession(
   stt=cartesia.STT(),  # defaults to ink-2
   turn_handling={
      "turn_detection": "stt",
   },
   # ... llm, tts, etc.
)

