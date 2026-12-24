from livekit.plugins import mistralai

session = AgentSession(
    tts=mistralai.TTS(
        model="voxtral-mini-tts-3",
        voice="voice_447",
    ),
    # ... llm, stt, etc.
)

