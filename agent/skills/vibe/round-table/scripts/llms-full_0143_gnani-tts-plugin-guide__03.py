from livekit.agents import AgentSession
from livekit.plugins import gnani

session = AgentSession(
   tts=gnani.TTS(
      voice="Pranav",
      model="timbre-v2.0",
      sample_rate=16000,
   ),
   # ... llm, stt, etc.
)

