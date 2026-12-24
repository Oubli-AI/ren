from livekit.plugins import perplexity

session = AgentSession(
    llm=perplexity.responses.LLM(
        model="perplexity/sonar",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

