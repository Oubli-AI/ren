from livekit.agents import AgentSession
from livekit.plugins import finesse

session = AgentSession(
   tts=finesse.TTS(
      voice="<your-voice-id>",
      language="hi",
   ),
   # ... llm, stt, etc.
)

