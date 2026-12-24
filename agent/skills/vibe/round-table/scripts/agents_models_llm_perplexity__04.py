from livekit.plugins import perplexity

session = AgentSession(
    llm=perplexity.LLM(
        model="sonar-pro",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

