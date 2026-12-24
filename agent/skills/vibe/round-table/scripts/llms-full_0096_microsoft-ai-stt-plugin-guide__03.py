from livekit.agents import AgentSession, inference
from livekit.plugins import microsoft_ai

vad = inference.VAD(model="silero")

session = AgentSession(
    vad=vad,
    stt=microsoft_ai.STT(vad=vad, language="en"),
    # ... llm, tts, etc.
)

