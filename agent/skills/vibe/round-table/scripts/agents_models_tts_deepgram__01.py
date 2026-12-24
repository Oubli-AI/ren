from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="deepgram/aura-2",
        voice="athena",
        language="en"
    ),
    # ... stt, llm, vad, turn_handling, etc.
)

