from livekit.agents import AgentSession
from livekit.plugins import nabrah

session = AgentSession(
    stt=nabrah.STT(
        recognition_model="eot_nabrah",
        language="ar-SA",
    ),
    turn_handling={"turn_detection": "stt", "endpointing": {"min_delay": 0}},
    # ... llm, tts, etc.
)

