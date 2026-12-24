from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.LLM(
        model="deepseek-ai/deepseek-v4.1-flash-1017",
        extra_kwargs={
            "max_tokens": 1000
        }
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

