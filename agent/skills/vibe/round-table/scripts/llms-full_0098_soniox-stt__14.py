from livekit.agents import AgentSession
from livekit.plugins import soniox

session = AgentSession(
   stt=soniox.STT(
      params=soniox.STTOptions(
         model="stt-rt-v6",
         max_endpoint_delay_ms=2000,
         endpoint_sensitivity=0.5,
         endpoint_latency_adjustment_level=2,
      )
   ),
# ... llm, tts, etc.
)

