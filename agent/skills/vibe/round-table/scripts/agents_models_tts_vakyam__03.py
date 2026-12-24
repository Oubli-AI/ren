from livekit.agents import AgentSession
from livekit.plugins import vakyam

session = AgentSession(
   tts=vakyam.TTS(
      model="raaga-v1",
      voice="Archana",
      language="ta-IN",
      sample_rate=24000,
   ),
   # ... llm, stt, etc.
)

