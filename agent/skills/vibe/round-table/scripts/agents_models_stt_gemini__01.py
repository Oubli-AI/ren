from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="google/gemini-transcribe-live-1",
        language="en"
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

