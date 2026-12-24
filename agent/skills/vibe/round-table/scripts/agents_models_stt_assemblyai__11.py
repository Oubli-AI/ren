from livekit.agents import inference
from livekit.plugins import assemblyai

session = AgentSession(
    stt=assemblyai.STT(
        model="assemblyai-stt-3-7-realtime-agent",
        min_turn_silence=100,
        max_turn_silence=1000,
        vad_threshold=0.3,
    ),
    vad=inference.VAD(model="silero", activation_threshold=0.3),
    # ... llm, tts, etc.
)

