from livekit.agents import Agent, AgentSession, inference
from livekit.plugins import keyframe

class MyAgent(Agent):
    def tts_node(self, text, model_settings):
        return keyframe.emotion_tts_node(self, text, model_settings)

session = AgentSession(
    tts=inference.TTS(
        model="cartesia/sonic-3.5",
        voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        # Word timings, so expressions change on the marked word
        extra_kwargs={"add_timestamps": True},
    ),
    expressive={"tts_instructions_append": keyframe.emotion_instructions()},
    # ... stt, llm, etc.
)

