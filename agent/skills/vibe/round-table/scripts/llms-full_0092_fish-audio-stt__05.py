from livekit.agents import AgentSession
from livekit.plugins import fishaudio

session = AgentSession(
    stt=fishaudio.STT(),
    # ... llm, tts, vad, turn_handling, etc.
)

