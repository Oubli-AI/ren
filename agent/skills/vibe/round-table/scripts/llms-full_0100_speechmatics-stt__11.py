speakers = await stt.get_speaker_ids()

# ... later, in a new session
stt = speechmatics.STT(
    enable_diarization=True,
    known_speakers=speakers,
)

