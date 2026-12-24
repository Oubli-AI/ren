from livekit.agents import AgentSession
from livekit.plugins import zoom_ai

session = AgentSession(
    tts=zoom_ai.TTS(voice="ava"),
    # ... llm, stt, etc.
)

