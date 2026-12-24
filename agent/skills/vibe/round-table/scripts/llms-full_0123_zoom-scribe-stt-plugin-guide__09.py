from livekit.agents import AgentSession, STTContextOptions, inference

session = AgentSession(
    stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
    stt_context_options=STTContextOptions(
        keyterms=["LiveKit"],
        keyterm_detection={
            "enabled": True,
            "turn_interval": 1,
        },
    ),
    # ... llm, tts, etc.
)

