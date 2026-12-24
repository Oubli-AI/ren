from livekit.agents import Agent, AgentSession
from livekit.plugins import elevenlabs, keyframe

class MyAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a friendly voice assistant.\n\n"
                + keyframe.emotion_instructions(style="brackets")
            ),
        )

    def tts_node(self, text, model_settings):
        return keyframe.emotion_tts_node(self, text, model_settings, style="brackets")

session = AgentSession(
    tts=elevenlabs.TTS(model="eleven_v3"),
    use_tts_aligned_transcript=True,
    # ... stt, llm, etc.
)

