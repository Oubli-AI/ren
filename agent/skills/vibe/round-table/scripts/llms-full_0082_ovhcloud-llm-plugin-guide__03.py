from livekit.plugins import openai

session = AgentSession(
    llm=openai.LLM.with_ovhcloud(
        model="gpt-oss-120b",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

