from livekit.agents import AgentSession
from livekit.plugins import fishaudio
from openai.types.realtime.realtime_audio_input_turn_detection import SemanticVad

session = AgentSession(
    llm=fishaudio.realtime.RealtimeModel(
        turn_detection=SemanticVad(
            type="semantic_vad",
            eagerness="medium",
            create_response=True,
            interrupt_response=True,
        ),
    ),
)

