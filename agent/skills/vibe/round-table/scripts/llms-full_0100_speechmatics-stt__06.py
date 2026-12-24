from livekit.agents import AgentSession, TurnHandlingOptions
from livekit.plugins import speechmatics

session = AgentSession(
    stt=speechmatics.STT(
        turn_detection_mode=speechmatics.TurnDetectionMode.VAD,
    ),
    turn_handling=TurnHandlingOptions(
        turn_detection="stt",
    ),
    # ... llm, tts, etc.
)

