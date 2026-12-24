from deepgram import DeepgramClient

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)
client.manage.v1.projects.usage.fields.list(
    project_id="123456-7890-1234-5678-901234",
    start="start",
    end="end",
)

