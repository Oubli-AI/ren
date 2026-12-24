handle = background_audio.play(
    AudioConfig(BuiltinAudioClip.OFFICE_AMBIENCE, volume=0.8, fade_in=1.0, fade_out=2.0)
)
await asyncio.sleep(5)

handle.stop()  # Starts a 2-second fade-out instead of stopping immediately
await handle.wait_for_playout()  # Returns after the fade-out completes

