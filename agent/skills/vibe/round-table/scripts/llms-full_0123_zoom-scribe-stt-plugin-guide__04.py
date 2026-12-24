from livekit.agents import AgentSession
from livekit.plugins import zoom_ai

session = AgentSession(
    stt=zoom_ai.STT(mode="fast"),
    # ... llm, tts, etc.
)

