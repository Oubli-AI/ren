turn_handling = {
    "interruption": {
        # To use adaptive interruption handling outside LiveKit Cloud and dev mode, uncomment the `mode` line.
        # Self-hosted usage past the monthly allowance is billed. See /deploy/admin/quotas-and-limits/#adaptive-interruption-handling for more information.
        # "mode": "adaptive",
        "min_duration": 0.5,
        "min_words": 0,
        "discard_audio_if_uninterruptible": True,
        "false_interruption_timeout": 2.0,
        "resume_false_interruption": True,
    },
}

