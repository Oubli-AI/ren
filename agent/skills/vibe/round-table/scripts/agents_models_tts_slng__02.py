from livekit.plugins import slng

session = AgentSession(
   tts=slng.TTS(
      model="deepgram/aura:2",
      voice="aura-2-thalia-en",
   ),
   # ... llm, stt, etc.
)

