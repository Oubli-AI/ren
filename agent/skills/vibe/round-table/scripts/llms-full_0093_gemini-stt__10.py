from livekit.agents import AgentSession, inference
from livekit.plugins import google

session = AgentSession(
    stt=google.beta.GeminiSTT(
        model="gemini-transcribe-1",
    ),
    vad=inference.VAD(model="silero"),
    # ... llm, tts, etc.
)

