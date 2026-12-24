from livekit.plugins import rime

session = AgentSession(
   tts=rime.TTS(
      model="coda",
      speaker="celeste",
      speed_alpha=0.9,
   ),
   # ... llm, stt, etc.
)

