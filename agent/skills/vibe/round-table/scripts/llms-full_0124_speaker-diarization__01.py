from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/nova-3",
        language="en",
        extra_kwargs={"diarize": True},
    ),
    # ... llm, tts, etc.
)

