from livekit.plugins import deepgram

session = AgentSession(
   tts=deepgram.TTS(
      model="aura-2-asteria-en",
   )
   # ... llm, stt, etc.
)

