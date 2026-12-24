from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.LLM(
        model="openai/chat-latest",
        provider="azure",
    ),
    # ... tts, stt, vad, turn_detection, etc.
)

