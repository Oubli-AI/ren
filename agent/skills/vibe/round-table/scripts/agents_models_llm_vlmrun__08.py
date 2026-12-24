from livekit.agents import AgentSession
from livekit.plugins import vlmrun

session = AgentSession(
    llm=vlmrun.LLM(),
    turn_handling={"preemptive_generation": {"enabled": False}},
    # ... stt, tts, vad, etc.
)

