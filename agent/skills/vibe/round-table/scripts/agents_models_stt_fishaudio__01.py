from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="fishaudio/transcribe-stream-2",
        language="en",
        extra_kwargs={
            "keyterms": ["LiveKit", "Fish Audio"],
        },
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

