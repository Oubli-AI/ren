from livekit.plugins import rime

session = AgentSession(
   tts=rime.TTS(
      model="coda",
      speaker="celeste",
      use_websocket=True,
      segment="bySentence",
   ),
   # ... llm, stt, etc.
)

