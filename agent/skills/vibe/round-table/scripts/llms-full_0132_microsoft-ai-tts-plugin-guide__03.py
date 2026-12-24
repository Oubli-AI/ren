from livekit.agents import AgentSession
from livekit.plugins import microsoft_ai

session = AgentSession(
    tts=microsoft_ai.TTS(
        voice="en-US-Harper",
        model="MAI-Voice-2.1-Flash",
        sample_rate=24000,
    ),
    # ... llm, stt, etc.
)

