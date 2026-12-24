stt = inference.STT(
    model="assemblyai/assemblyai-stt-3-7-realtime-agent",
    extra_kwargs={
        "speaker_labels": True,
    },
)

