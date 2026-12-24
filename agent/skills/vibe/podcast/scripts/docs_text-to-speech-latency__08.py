# Install dependencies: pip install requests simpleaudio
import os
import requests
import simpleaudio as sa

headers = {
    "Authorization": f"Token {os.environ['DEEPGRAM_API_KEY']}",
    "Content-Type": "application/json",
}
response = requests.post(
    "https://api.deepgram.com/v1/speak?model=aura-2-thalia-en&encoding=linear16&container=wav",
    headers=headers,
    json={"text": "Hello world!"},
)
response.raise_for_status()

with open("out.wav", "wb") as audio_file:
    audio_file.write(response.content)

play_obj = sa.WaveObject.from_wave_file("out.wav").play()
play_obj.wait_done()
