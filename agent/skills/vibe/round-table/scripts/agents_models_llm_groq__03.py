from livekit.plugins import groq

session = AgentSession(
    llm=groq.LLM(
        model="llama-3.3-70b-versatile"
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

