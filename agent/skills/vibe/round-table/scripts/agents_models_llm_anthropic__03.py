from livekit.plugins import anthropic

session = AgentSession(
    llm=anthropic.LLM(
        model="claude-sonnet-4-6",
        temperature=0.8,
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

