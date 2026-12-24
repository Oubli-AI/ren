from livekit.plugins import xai

# Use Responses API (recommended)
session = AgentSession(
    llm=xai.responses.LLM(
        model="grok-4.3",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

