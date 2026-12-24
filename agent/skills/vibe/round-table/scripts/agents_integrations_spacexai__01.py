from livekit.agents import AgentSession, inference

session = AgentSession(
    stt=inference.STT(model="xai/stt-2", language="en"),
    llm=inference.LLM(model="xai/grok-4.20-0309-non-reasoning"),
    tts=inference.TTS(model="xai/tts-1", voice="carina"),
    expressive=True,
    # ... vad, turn_handling
)

