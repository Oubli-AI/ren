from livekit.agents import AgentSession

session = AgentSession(
    llm="openai/chat-latest",
    # ... tts, stt, vad, turn_handling, etc.
)

