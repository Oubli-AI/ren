from livekit.plugins import google

session = AgentSession(
    llm=google.LLM(
        model="gemini-3-flash-preview",
        thinking_config={
            "thinking_level": "medium",
        },
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

