from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="xai/stt-2",
        language="en"
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

