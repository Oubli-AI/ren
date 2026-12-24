from livekit.agents import AgentSession
from livekit.plugins import assemblyai

session = AgentSession(
    # Without a model, AssemblyAI runs its default model, assemblyai-tts-1-1
    tts=assemblyai.TTS(
        voice="aai-montgomery",
    ),
    # ... llm, stt, etc.
)

