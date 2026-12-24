from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="soniox/stt-rt-v6",
        language="multi",
        extra_kwargs={"context": {"terms": ["LiveKit", "Soniox"]}},
    ),
)

