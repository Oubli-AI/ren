from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="speechmatics/linden-1",
        language="en"
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

