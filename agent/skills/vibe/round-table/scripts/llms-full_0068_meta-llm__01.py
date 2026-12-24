from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.LLM(
        model="meta/muse-spark-1.3",
        extra_kwargs={
            "reasoning_effort": "minimal",
            "max_completion_tokens": 1024,
        },
    ),
    # ... stt, tts, vad, turn_handling, etc.
)

