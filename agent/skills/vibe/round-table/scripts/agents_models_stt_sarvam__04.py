from livekit.agents import AgentSession
from livekit.plugins import sarvam

session = AgentSession(
   stt=sarvam.STTRealtime(
      language="en-IN",
      stream_type="balanced",
   ),
   # ... llm, tts, etc.
)

