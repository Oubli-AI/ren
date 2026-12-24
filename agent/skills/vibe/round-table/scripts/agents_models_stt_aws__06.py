from livekit.agents import inference
from livekit.plugins import aws

session = AgentSession(
   stt = aws.STT(
      identify_multiple_languages=True,
      language_options="en-US,es-US,fr-FR",
   ),
   turn_detection=inference.TurnDetector(),
   # ... llm, tts, etc.
)

