from livekit.plugins import speechify

session = AgentSession(
   tts=speechify.TTS(
      model="simba-3.5",
      voice_id="dominic_32",
   )
   # ... llm, stt, etc.
)

