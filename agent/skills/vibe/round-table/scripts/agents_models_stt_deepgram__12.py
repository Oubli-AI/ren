stt = deepgram.STTv2(model="flux-general-en")

session = AgentSession(
    stt=stt,
    # ... llm, tts, etc.
)

# Later in the session, wait longer before ending a turn and boost new terminology.
stt.update_options(
    eot_threshold=0.85,
    keyterm=["LiveKit", "Deepgram"],
)

