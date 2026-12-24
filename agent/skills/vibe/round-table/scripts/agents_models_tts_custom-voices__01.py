from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="fishaudio/s3-pro",
        voice="v_RT5PsNhXvMaB",
    ),
    # ... llm, stt, etc.
)

