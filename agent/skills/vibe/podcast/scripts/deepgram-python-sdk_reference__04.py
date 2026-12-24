from deepgram import DeepgramClient

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)

with open("audio.wav", "rb") as f:
    response = client.listen.v1.media.transcribe_file(request=f)

