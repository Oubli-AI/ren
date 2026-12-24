from livekit.plugins import xai

session = AgentSession(
    stt=xai.STT(
        language="en",
    ),
    # ... llm, tts, etc.
)

