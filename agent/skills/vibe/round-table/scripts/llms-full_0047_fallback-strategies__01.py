from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/nova-3",
        language="en",
        fallback=[
            {"model": "assemblyai/universal-streaming"},
        ],
    ),
    tts=inference.TTS(
        model="fishaudio/s3-pro",
        voice="fa4c9eb3dccc4806b382b40d61c6b10a",
        language="en",
        fallback=[
            {
                "model": "cartesia/sonic-3",
                "voice": "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
            },
        ],
    ),
    # ... llm, etc.
)

