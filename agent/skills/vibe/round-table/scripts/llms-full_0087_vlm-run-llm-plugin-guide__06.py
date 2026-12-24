from livekit.agents import AgentSession, APIConnectOptions, SessionConnectOptions
from livekit.plugins import openai

session = AgentSession(
    llm=openai.LLM.with_vlmrun(),
    conn_options=SessionConnectOptions(
        llm_conn_options=APIConnectOptions(timeout=130.0),
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

