from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="meta/muse-voice-transcribe-1.0",
        language="en",
        extra_kwargs={
            "keywords": ["LiveKit", "Muse"],
        },
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

