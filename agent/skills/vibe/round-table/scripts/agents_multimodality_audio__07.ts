const session = new voice.AgentSession({
    // ... llm, stt, etc.
    turnHandling: {
      preemptiveGeneration: {
        preemptiveTts: true,       // also run TTS before turn confirmation
        maxSpeechDuration: 10_000, // skip if user speaks longer than 10s (ms)
        maxRetries: 3,             // max preemptive attempts per turn
      },
    },
});

