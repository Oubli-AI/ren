import logging

from livekit.agents import AgentSession, tts
from livekit.plugins import cartesia, inworld

logger = logging.getLogger("agent")

fallback_tts = tts.FallbackAdapter([cartesia.TTS(...), inworld.TTS(...)])

@fallback_tts.on("tts_availability_changed")
def on_tts_availability_changed(ev: tts.AvailabilityChangedEvent):
    state = "available" if ev.available else "unavailable"
    logger.warning(f"{ev.tts.label} is {state}")

session = AgentSession(
    tts=fallback_tts,
    # ... stt, llm, etc.
)

