from livekit.agents import AgentSession
from livekit.plugins import fishaudio

session = AgentSession(
    llm=fishaudio.realtime.RealtimeModel(model="realtime-1-mini"),
)

