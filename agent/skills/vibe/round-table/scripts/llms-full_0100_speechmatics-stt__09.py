stt = inference.STT(
    model="speechmatics/linden-1",
    extra_kwargs={
        # "none" or "speaker"
        "diarization": "speaker",
    },
)

