from livekit.agents import AgentSession

session = AgentSession(
    llm="google/gemini-4-neon",
    # ... tts, stt, vad, turn_handling, etc.
)

