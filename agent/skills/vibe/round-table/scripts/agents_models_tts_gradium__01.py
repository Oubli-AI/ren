from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="gradium/default",
        voice="4SZHfMpw-p46Ywgs",
        language="en"
    ),
    # ... llm, stt, vad, turn_handling, etc.
)

