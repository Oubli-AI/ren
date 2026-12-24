from livekit.agents import Agent
from livekit.plugins import keyframe

class MyAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a friendly voice assistant.\n\n"
                + keyframe.emotion_instructions()
            ),
        )

    def tts_node(self, text, model_settings):
        return keyframe.emotion_tts_node(self, text, model_settings)

