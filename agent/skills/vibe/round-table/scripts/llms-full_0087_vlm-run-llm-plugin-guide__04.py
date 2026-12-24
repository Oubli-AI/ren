from livekit.agents import AgentSession
from livekit.plugins import openai

session = AgentSession(
    llm=openai.LLM.with_vlmrun(
        model="qwen/qwen3.8-27b",
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

