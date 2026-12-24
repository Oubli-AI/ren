from livekit.plugins import mistralai

session = AgentSession(
    stt=mistralai.STT(
        model="voxtral-mini-transcribe-realtime-3",
        language="en",
    ),
    # ... llm, tts, etc.
)

