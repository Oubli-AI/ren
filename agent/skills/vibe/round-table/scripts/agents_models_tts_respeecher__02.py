from livekit.plugins import respeecher

session = AgentSession(
    tts=respeecher.TTS(
        model="/public/tts/en-rt",
        voice_id="samantha",
    ),
    # ... llm, stt, etc.
)

