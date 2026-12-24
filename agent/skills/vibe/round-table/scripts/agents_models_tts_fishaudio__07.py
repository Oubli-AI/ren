from livekit.plugins import fishaudio

session = AgentSession(
    tts=fishaudio.TTS(
        model="s3-pro",
        voice_id="933563129e564b19a115bedd57b7406a",
    ),
    # ... llm, stt, etc.
)

