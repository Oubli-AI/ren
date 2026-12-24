from livekit.agents import AgentSession
from livekit.plugins import reson8

session = AgentSession(
    stt=reson8.STT(model="rumble-2"),
    turn_handling={"turn_detection": "stt"},
    # ... llm, tts, etc.
)

