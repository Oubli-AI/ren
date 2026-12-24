from livekit.plugins import simplismart

session = AgentSession(
   tts=simplismart.TTS(
      model="canopylabs/orpheus-3b-0.1-ft",
      voice="tara",
   )
   # ... llm, stt, etc.
)

