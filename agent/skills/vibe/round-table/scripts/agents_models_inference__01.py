from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(
        model="deepgram/flux-general",
        language="en"
    ),
    llm=inference.LLM(
        model="google/gemma-4-31b-it",
    ),
    tts=inference.TTS(
        model="fishaudio/s3-pro",
        voice="fa4c9eb3dccc4806b382b40d61c6b10a",
    ),
)

