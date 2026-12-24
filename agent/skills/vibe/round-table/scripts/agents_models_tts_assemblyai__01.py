from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="assemblyai/assemblyai-tts-1-1",
        voice="aai-montgomery",
        language="en"
    ),
    # ... llm, stt, vad, turn_handling, etc.
)

