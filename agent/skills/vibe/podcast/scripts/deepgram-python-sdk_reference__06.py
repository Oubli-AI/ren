from deepgram import DeepgramClient

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)
client.manage.v1.models.get(
    model_id="af6e9977-99f6-4d8f-b6f5-dfdf6fb6e291",
)

