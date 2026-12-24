from livekit.agents import AgentSession
from livekit.plugins import rime
from rimelabs_sdk.realtime import TurnDetection

session = AgentSession(
    llm=rime.realtime.RealtimeModel(
        turn_detection=TurnDetection(eagerness="low"),
    ),
)

