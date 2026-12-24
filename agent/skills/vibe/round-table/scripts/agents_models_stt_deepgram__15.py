stt=inference.STT(
    model="deepgram/nova-3-general",
    extra_kwargs={
        "diarize": True,
    },
)

