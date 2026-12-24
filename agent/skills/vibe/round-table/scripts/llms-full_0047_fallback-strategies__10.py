from livekit.agents import AgentSession, llm
from livekit.plugins import google, openai

realtime_llm = llm.RealtimeModelFallbackAdapter(
    [
        openai.realtime.RealtimeModel(),
        openai.realtime.RealtimeModel.with_azure(azure_deployment="gpt-realtime"),
        google.realtime.RealtimeModel(),
    ]
)

session = AgentSession(llm=realtime_llm)

