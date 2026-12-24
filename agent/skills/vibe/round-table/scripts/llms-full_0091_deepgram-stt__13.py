session = AgentSession(
    turn_handling=TurnHandlingOptions(
        turn_detection="stt",
    ),
    stt=deepgram.STTv2(
        model="flux-general-en",
        eager_eot_threshold=0.4,
    ),
    # ... llm, tts, etc.
)

