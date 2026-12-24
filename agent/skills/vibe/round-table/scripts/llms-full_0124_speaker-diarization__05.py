from livekit.agents import AgentSession, inference, stt

session = AgentSession(
    stt=stt.MultiSpeakerAdapter(
        stt=inference.STT(
            model="deepgram/nova-3",
            language="en",
            extra_kwargs={"diarize": True},
        ),
        background_format="[Background speaker {speaker_id}] {text}",
    ),
    # ... llm, tts, etc.
)

