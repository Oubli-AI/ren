from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="inworld/inworld-tts-2", 
        voice="Ashley", 
        language="en"
    ),
    # ... llm, stt, vad, turn_handling, etc.
)

