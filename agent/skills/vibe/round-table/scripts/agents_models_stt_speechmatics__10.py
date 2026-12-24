stt = speechmatics.STT(
    enable_diarization=True,
    speaker_format="<{speaker_id}>{text}</{speaker_id}>",
)

