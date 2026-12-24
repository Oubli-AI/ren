from livekit.plugins import openai

session = AgentSession(
    tts=openai.TTS(
        model="kokoro",
        voice="af_alloy",
        api_key="not-needed",
        base_url="http://localhost:8880/v1",
        response_format="wav",
    ),
    # ... llm, stt, vad, turn_detection, etc.
)

