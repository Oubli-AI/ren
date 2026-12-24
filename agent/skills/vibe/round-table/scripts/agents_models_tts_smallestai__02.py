from livekit.plugins import smallestai

session = AgentSession(
    tts=smallestai.TTS(
        model="lightning_v3.1_pro",
        voice_id="meher",
    ),
    # ... llm, stt, etc.
)

