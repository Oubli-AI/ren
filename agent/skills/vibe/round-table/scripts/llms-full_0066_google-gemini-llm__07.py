from livekit.plugins import google

session = AgentSession(
    llm=google.LLM(
        model="gemini-4-neon",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

