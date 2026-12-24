from livekit.agents import AgentSession, inference

session = AgentSession(
    tts=inference.TTS(
        model="xai/tts-1", 
        voice="ara", 
        language="en"
    ),
    # ... stt, llm, vad, turn_handling, etc.
)

