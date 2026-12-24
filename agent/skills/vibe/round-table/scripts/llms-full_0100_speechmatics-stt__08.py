from livekit.agents import inference

stt = inference.STT(
    model="speechmatics/linden-1",
    extra_kwargs={
        "additional_vocab": [
            {"content": "Speechmatics"},
            {"content": "LiveKit", "sounds_like": ["live kit"]},
        ],
    },
)

