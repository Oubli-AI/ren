from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/nova-3",
        language="en",
        region_restrictions="eu",
    ),
    llm=inference.LLM(
        model="google/gemma-4-31b-it",
        region_restrictions="eu",
    ),
    tts=inference.TTS(
        model="cartesia/sonic-3",
        voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        region_restrictions="eu",
    ),
)

