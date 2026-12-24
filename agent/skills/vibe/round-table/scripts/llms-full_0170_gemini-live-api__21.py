from google.genai import types
from livekit.agents import AgentSession, TurnHandlingOptions, inference

session = AgentSession(
   turn_handling=TurnHandlingOptions(
      turn_detection=inference.TurnDetector(),
   ),
   llm=google.realtime.RealtimeModel(
      realtime_input_config=types.RealtimeInputConfig(
         automatic_activity_detection=types.AutomaticActivityDetection(
            disabled=True,
         ),
      ),
   ),
)

