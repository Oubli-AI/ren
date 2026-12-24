from livekit.agents import inference

# Use with Cartesia
tts_cartesia = inference.TTS(
    model="cartesia/sonic-3",
    voice="v_RT5PsNhXvMaB",
)

# Use with Inworld
tts_inworld = inference.TTS(
    model="inworld/inworld-tts-2",
    voice="v_RT5PsNhXvMaB",
)

