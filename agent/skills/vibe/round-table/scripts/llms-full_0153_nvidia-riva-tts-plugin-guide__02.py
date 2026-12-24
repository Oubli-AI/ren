from livekit.plugins import nvidia

session = AgentSession(
   tts=nvidia.TTS(
      voice="Magpie-Multilingual.EN-US.Leo",
      language_code="en-US",
   ),
   # ... llm, stt, etc.
)

