from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.LLM(
        model="openai/gpt-5.3-chat-latest",
        extra_kwargs={
            "temperature": 0.7,
            "max_completion_tokens": 1000,
        }
    ),
    # ... tts, stt, vad, turnHandling, etc.
)

