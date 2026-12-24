from livekit.agents import AgentSession
from livekit.plugins import lokutor

session = AgentSession(
    tts=lokutor.TTS(
        voice="F1",
        language="es",
    ),
    # ... llm, stt, etc.
)

