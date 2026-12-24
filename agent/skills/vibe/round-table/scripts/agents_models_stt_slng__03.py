stt = slng.STT(model="deepgram/nova:3")
session = AgentSession(
   stt=stt,
   # ... llm, tts, etc.
)

stt.attach_to_session(session)

