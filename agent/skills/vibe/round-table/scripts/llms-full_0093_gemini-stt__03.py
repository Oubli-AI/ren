from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="google/gemini-transcribe-live-1",
        extra_kwargs={
            "language_codes": ["en-US", "es-ES"],
            "custom_vocabulary": ["LiveKit", "Agents Playground"],
        },
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

