session = AgentSession(
    stt=zoom_ai.STT(diarization=True),
    turn_handling={"turn_detection": "stt"},
    # ... llm, tts, etc.
)

