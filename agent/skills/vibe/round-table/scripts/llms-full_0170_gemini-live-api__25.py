from google.genai.types import Modality

session = AgentSession(
    llm=google.realtime.RealtimeModel(modalities=[Modality.TEXT]),
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
)

