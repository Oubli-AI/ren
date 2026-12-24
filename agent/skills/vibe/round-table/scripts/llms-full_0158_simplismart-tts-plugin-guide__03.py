from livekit.plugins import simplismart

session = AgentSession(
   tts=simplismart.TTS(
      model="qwen-tts",
      voice="Chelsie",
      base_url="https://<your-deployment-endpoint>/v1/audio/speech",
      language="English",
      leading_silence=True,
   )
   # ... llm, stt, etc.
)

