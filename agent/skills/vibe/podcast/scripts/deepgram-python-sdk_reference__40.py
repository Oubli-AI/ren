from deepgram import DeepgramClient

client = DeepgramClient(
    api_key="YOUR_API_KEY",
)
client.speak.v1.audio.generate(
    text="text",
)

