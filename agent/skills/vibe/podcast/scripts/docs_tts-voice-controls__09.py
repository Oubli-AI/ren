from deepgram import DeepgramClient

client = DeepgramClient(api_key="YOUR_API_KEY")

# Inline IPA replacements with escaped curly braces
text = r'Take \{"word": "Azathioprine", "pronounce": "æzəˈθaɪəpɹiːn"\} twice daily with \{"word": "dupilumab", "pronounce": "duːˈpɪljuːmæb"\}.'

response = client.speak.v2.audio.generate(
    text=text,
    model="flux-haley-en",
    encoding="mp3",
)

audio_bytes = b"".join(response)
with open("medical_instructions.mp3", "wb") as f:
    f.write(audio_bytes)
