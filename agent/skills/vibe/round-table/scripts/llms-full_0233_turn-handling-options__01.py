from livekit.agents import AgentSession, TurnHandlingOptions, inference

session = AgentSession(
    turn_handling=TurnHandlingOptions(
        turn_detection=inference.TurnDetector(),
        endpointing={
            "mode": "fixed",
            "min_delay": 0.5,
            "max_delay": 3.0,
        },
        interruption={
            # To use adaptive interruption handling outside LiveKit Cloud and dev mode, uncomment the `mode` line.
            # Self-hosted usage past the monthly allowance is billed. See /deploy/admin/quotas-and-limits/#adaptive-interruption-handling for more information.
            # "mode": "adaptive",
            "min_duration": 0.5,
            "resume_false_interruption": True,
        },
        preemptive_generation={
            "preemptive_tts": True,
        },
    ),
    # ... other parameters
)

