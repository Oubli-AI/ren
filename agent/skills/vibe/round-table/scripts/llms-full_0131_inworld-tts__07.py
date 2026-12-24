from livekit.plugins import inworld

session = AgentSession(
   tts=inworld.TTS(model="inworld-tts-2", voice="Ashley")
   # ... llm, stt, etc.
)

