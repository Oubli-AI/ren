from livekit.plugins import openai

session = AgentSession(
    llm=openai.LLM.with_fireworks(
        model="accounts/fireworks/models/llama-v3p3-70b-instruct",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

