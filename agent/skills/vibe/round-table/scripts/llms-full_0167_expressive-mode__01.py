from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
    llm=inference.LLM(model="google/gemma-4-31b-it"),
    tts=inference.TTS(model="fishaudio/s3-pro", voice="b347db033a6549378b48d00acb0d06cd"),
    expressive=True,
    # ... vad, turn_detection
)

