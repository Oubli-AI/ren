from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="rime/coda",
        voice="celeste",
        language="en"
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

