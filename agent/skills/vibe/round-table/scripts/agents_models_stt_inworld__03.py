from livekit.agents import AgentSession
from livekit.plugins import inworld

session = AgentSession(
   stt=inworld.STT(
      model="inworld/inworld-stt-1",
      language="en-US",
   ),
   # ... llm, tts, etc.
)

