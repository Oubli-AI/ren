session = AgentSession(
    turn_handling={
        "preemptive_generation": {
            "preemptive_tts": True,       # also run TTS before turn confirmation
            "max_speech_duration": 10.0,  # skip if user speaks longer than 10s
            "max_retries": 3,             # max preemptive attempts per turn
        },
    },
    # ... STT, LLM, TTS, etc.
)

