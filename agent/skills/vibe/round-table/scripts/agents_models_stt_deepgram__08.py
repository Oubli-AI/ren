from livekit.plugins import deepgram

session = AgentSession(
   stt=deepgram.STT(
      model="nova-3",
      language="en",
   ),
   # ... llm, tts, etc.
)

