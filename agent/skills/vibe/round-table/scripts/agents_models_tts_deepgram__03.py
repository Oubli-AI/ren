from livekit.agents import AgentSession

session = AgentSession(
    tts="deepgram/aura-2:athena",
    # ... stt, llm, vad, turn_handling, etc.
)

