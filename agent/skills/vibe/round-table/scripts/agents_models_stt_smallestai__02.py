from livekit.plugins import smallestai

session = AgentSession(
    stt=smallestai.STT(
        language="en",
    ),
    # ... llm, tts, etc.
)

