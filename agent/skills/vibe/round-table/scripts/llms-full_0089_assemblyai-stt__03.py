from livekit.agents import AgentSession

session = AgentSession(
    stt="assemblyai/assemblyai-stt-3-7-realtime-agent:en",
    # ... llm, tts, vad, turn_handling, etc.
)

