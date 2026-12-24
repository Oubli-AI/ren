from deepgram import DeepgramClient

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)
client.manage.v1.projects.models.get(
    project_id="123456-7890-1234-5678-901234",
    model_id="af6e9977-99f6-4d8f-b6f5-dfdf6fb6e291",
)

