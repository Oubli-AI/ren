from livekit.plugins import cerebras

session = AgentSession(
    llm=cerebras.LLM(
        model="llama3.1-8b",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

