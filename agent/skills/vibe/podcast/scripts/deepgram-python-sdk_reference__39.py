from deepgram import DeepgramClient

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)
client.self_hosted.v1.distribution_credentials.delete(
    project_id="123456-7890-1234-5678-901234",
    distribution_credentials_id="8b36cfd0-472f-4a21-833f-2d6343c3a2f3",
)

