from livekit.plugins import mistralai

tts = mistralai.TTS(
    model="voxtral-mini-tts-3",
    use_realtime=True,
)

