from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="assemblyai/assemblyai-stt-3-7-realtime-agent", 
        language="en"
    ),
    # ... llm, tts, vad, turn_handling, etc.
)

