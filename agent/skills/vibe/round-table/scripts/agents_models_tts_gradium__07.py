from livekit.agents import AgentSession
from livekit.plugins import gradium

session = AgentSession(
    tts=gradium.TTS(
        model_name="default",
        voice_id="YTpq7expH9539ERJ",
    ),
    # ... llm, stt, etc.
)

