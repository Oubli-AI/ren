from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="fishaudio/s3-pro",
        voice="b347db033a6549378b48d00acb0d06cd",
        language="en",
        extra_kwargs={
            "speed": 1.5,
            "volume": 1.2,
        }
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

