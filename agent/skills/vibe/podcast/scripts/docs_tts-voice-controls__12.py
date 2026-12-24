from deepgram import DeepgramClient

client = DeepgramClient(api_key="YOUR_API_KEY")

text = r"Your appointment is on Tuesday at 3 PM. \{pause:800ms\} Reply YES to confirm."

response = client.speak.v2.audio.generate(
    text=text,
    model="flux-haley-en",
    encoding="mp3",
    speed=0.9,
)

audio_bytes = b"".join(response)
with open("appointment_reminder.mp3", "wb") as f:
    f.write(audio_bytes)
