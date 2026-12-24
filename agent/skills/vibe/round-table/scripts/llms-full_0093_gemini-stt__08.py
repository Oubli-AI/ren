from livekit.agents import AgentSession
from livekit.plugins import google

session = AgentSession(
    stt=google.beta.GeminiSTT(
        model="gemini-transcribe-live-1",
    ),
    # ... llm, tts, etc.
)

