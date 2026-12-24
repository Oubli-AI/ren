from livekit.agents import AgentSession
from livekit.plugins import lokutor

session = AgentSession(
    stt=lokutor.STT(language="es"),
    # ... llm, tts, etc.
)

