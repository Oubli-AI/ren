const session = new voice.AgentSession({
    turnHandling: {
        turnDetection: new inference.TurnDetector(),
        endpointing: {
            minDelay: 500,
            maxDelay: 3000,
        },
        interruption: {
            // To use adaptive interruption handling outside LiveKit Cloud and dev mode, uncomment the `mode` line.
            // Self-hosted usage past the monthly allowance is billed. See /deploy/admin/quotas-and-limits/#adaptive-interruption-handling for more information.
            // mode: 'adaptive',
            minDuration: 500,
            resumeFalseInterruption: true,
        },
        preemptiveGeneration: {
            preemptiveTts: true,
        },
    },
    // ... other parameters
});

