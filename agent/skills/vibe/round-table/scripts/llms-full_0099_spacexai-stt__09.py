stt = inference.STT(
    model="xai/stt-2",
    extra_kwargs={
        "diarize": True,
    },
)

