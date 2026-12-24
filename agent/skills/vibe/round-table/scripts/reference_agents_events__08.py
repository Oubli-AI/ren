from livekit.agents import inference

inference_tts = inference.TTS(
    model="fishaudio/s3-pro",
    voice="fa4c9eb3dccc4806b382b40d61c6b10a",
    fallback=["rime/coda:celeste"],
)

@inference_tts.on("fallback_activated")
def on_fallback_activated(event: inference.FallbackActivatedEvent):
    print(f"Fallback to {event.provider}/{event.model}, cause: {event.cause}")

