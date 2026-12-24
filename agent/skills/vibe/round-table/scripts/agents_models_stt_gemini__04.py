from livekit.agents import AgentSession

session = AgentSession(
    stt="google/gemini-transcribe-live-1:en",
    # ... llm, tts, vad, turn_handling, etc.
)

