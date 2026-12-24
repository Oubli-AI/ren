const turnHandling = {
    interruption: {
        // To use adaptive interruption handling outside LiveKit Cloud and dev mode, uncomment the `mode` line.
        // Self-hosted usage past the monthly allowance is billed. See /deploy/admin/quotas-and-limits/#adaptive-interruption-handling for more information.
        // mode: 'adaptive',
        minDuration: 500,
        minWords: 0,
        discardAudioIfUninterruptible: true,
        falseInterruptionTimeout: 2000,
        resumeFalseInterruption: true,
    },
};

