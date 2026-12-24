from livekit.plugins import baseten

session = AgentSession(
   # Streaming Whisper, the default model.
   stt=baseten.STT(model_id="<your-model-id>"),
   # ... llm, tts, etc.
)

