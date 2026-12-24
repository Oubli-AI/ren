from livekit.plugins import slng

session = AgentSession(
   stt=slng.STT(
      model="deepgram/nova:3",
   ),
   # ... llm, tts, etc.
)

