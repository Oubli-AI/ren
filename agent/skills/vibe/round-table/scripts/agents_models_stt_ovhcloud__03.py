from livekit.plugins import openai
session = AgentSession(
   stt=openai.STT.with_ovhcloud(
      model="whisper-large-v3-turbo",
      language="en",
   ),
   # ... tts, llm, vad, turn_handling, etc.
)

