from livekit.agents import AgentSession
from livekit.plugins import google

session = AgentSession(
    tts=google.beta.GeminiTTS(
        model="gemini-3.8-flash-tts",
        voice_name="Zephyr",
        instructions="Speak in a friendly and engaging tone.",
    ),
    # ... llm, stt, etc.
)

