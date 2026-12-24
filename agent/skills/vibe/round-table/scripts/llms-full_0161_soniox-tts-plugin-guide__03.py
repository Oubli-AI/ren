from livekit.plugins import soniox

session = AgentSession(
   tts=soniox.TTS(),
   # ... llm, stt, etc.
)

