from livekit.agents import AgentSession, STTContextOptions, inference

session = AgentSession(
    stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
    stt_context_options=STTContextOptions(
        keyterms=["LiveKit", "Acme Corp"],
    ),
    # ... llm, tts, etc.
)

