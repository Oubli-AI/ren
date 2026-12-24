const session = new voice.AgentSession({
    stt: new deepgram.STTv2({
        model: "flux-general-en",
        eagerEotThreshold: 0.4,
    }),
    turnHandling: {
        turnDetection: "stt",
    },
    // ... llm, tts, etc.
});

