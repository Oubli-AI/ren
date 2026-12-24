from livekit.plugins import smallestai

session = AgentSession(
    stt=smallestai.STT(
        language="en",
        diarize=True,
    ),
    # ... llm, tts, etc.
)

