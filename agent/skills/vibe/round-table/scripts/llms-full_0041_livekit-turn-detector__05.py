session = AgentSession(
    turn_handling=TurnHandlingOptions(
        turn_detection=inference.TurnDetector(),
    ),
    stt=inference.STT(language="es"),
    # ... tts, llm, etc.
)

