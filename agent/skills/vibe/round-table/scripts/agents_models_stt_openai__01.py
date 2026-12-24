from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="openai/gpt-live-transcribe",
        language="en",
        sample_rate=24000
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

