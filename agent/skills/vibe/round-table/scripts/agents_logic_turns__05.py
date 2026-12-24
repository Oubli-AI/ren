from livekit.agents import AgentSession, TurnHandlingOptions, inference
from livekit.plugins import silero
from livekit.plugins.openai import realtime

session = AgentSession(
    # turn off the model's server-side turn detection so the agent drives turn-taking
    llm=realtime.RealtimeModel(turn_detection=None),
    vad=silero.VAD.load(),
    turn_handling=TurnHandlingOptions(
        turn_detection=inference.TurnDetector(),
    ),
    # ... tts, etc.
)

