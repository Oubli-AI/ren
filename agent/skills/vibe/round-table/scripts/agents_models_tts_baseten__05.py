from livekit.plugins.baseten import register_voice

await register_voice(
    model_endpoint="wss://model-<id>.api.baseten.co/environments/production/websocket",
    name="my_voice",
    ref_audio_path="./reference.wav",
    ref_text="Transcript of the reference audio.",
)

