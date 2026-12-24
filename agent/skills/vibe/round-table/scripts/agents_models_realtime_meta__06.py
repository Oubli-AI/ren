from livekit.agents import AgentSession
from livekit.plugins import meta

session = AgentSession(
    llm=meta.realtime.RealtimeModel(web_search=True),
)

