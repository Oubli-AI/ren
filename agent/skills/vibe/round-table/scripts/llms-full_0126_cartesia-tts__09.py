from livekit.plugins import cartesia

tts = cartesia.TTS(
    model="sonic-3",
    voice="f786b574-daa5-4673-aa0c-cbe3e8534c02",
)

# Release the pooled connection when the job shuts down.
ctx.add_shutdown_callback(tts.aclose)

