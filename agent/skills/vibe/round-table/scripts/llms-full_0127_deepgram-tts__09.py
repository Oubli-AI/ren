from livekit.plugins import deepgram

session = AgentSession(
   tts=deepgram.TTSv2(
      model="flux-alexis-en",
   ),
   # ... llm, stt, etc.
)

