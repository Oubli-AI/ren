const session = new voice.AgentSession({
    turnHandling: {
        userTurnLimit: {
            maxWords: 100,
            maxDuration: 30_000,
        },
    },
    // ... other parameters
});

