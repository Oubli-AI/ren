from livekit.plugins import respeecher

voices = await respeecher.list_voices(model="/public/tts/en-rt")
for voice in voices:
    print(voice.id)

