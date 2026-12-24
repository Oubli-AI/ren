from livekit.plugins import mistralai, silero

session = AgentSession(
    stt=mistralai.STT(
        model="voxtral-mini-transcribe-realtime-3",
        diarize=True,
        vad=silero.VAD.load(),
    ),
    turn_handling={
        "turn_detection": "stt",
    },
    # ... llm, tts, etc.
)

