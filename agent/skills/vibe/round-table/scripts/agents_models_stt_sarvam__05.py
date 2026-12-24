from livekit.agents import AgentSession
from livekit.plugins import sarvam

session = AgentSession(
   stt=sarvam.STT(
      language="en-IN",
      model="saaras:v4",
      mode="transcribe",  # default
      sample_rate=16000,
      high_vad_sensitivity=True,
   ),
   # ... llm, tts, etc.
)

