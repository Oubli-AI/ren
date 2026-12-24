from livekit.plugins import speechmatics

session = AgentSession(
    stt=speechmatics.STT(),
    # ... llm, tts, etc.
)

