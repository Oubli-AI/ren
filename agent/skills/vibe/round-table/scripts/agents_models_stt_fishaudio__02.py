from livekit.agents import AgentSession

session = AgentSession(
    stt="fishaudio/transcribe-stream-2:en",
    # ... llm, tts, vad, turn_handling, etc.
)

