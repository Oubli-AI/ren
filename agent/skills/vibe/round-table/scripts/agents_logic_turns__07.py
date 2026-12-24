session = AgentSession(
    turn_handling=TurnHandlingOptions(
        turn_detection="vad",
    ),
    # ... stt, tts, llm, etc.
)

