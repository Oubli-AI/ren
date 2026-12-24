from livekit.plugins import xai

session = AgentSession(
  tts = xai.TTS(
    voice="ara",
  ),
  # ... llm, stt, etc.
)

