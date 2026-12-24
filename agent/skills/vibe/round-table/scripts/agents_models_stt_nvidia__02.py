from livekit.plugins import nvidia

session = AgentSession(
   stt=nvidia.STT(
      language_code="en-US",
   ),
   # ... llm, tts, etc.
)

