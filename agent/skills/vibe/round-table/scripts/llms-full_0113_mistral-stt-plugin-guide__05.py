from livekit.plugins import mistralai

session = AgentSession(
    stt=mistralai.STT(
        model="voxtral-mini-transcribe-realtime-3",
        turn_detection={"min_silence_ms": 400, "end_timeout_ms": 1500},
    ),
    turn_handling={
        "turn_detection": "stt",
    },
    # ... llm, tts, etc.
)

