from livekit.plugins import bland

session = AgentSession(
    tts=bland.TTS(
        voice_id="2f29fdbb-c55e-4add-9c7c-93437ebf379d",
    ),
    # ... llm, stt, etc.
)

