const session = new voice.AgentSession({
    // ... llm, stt, etc.
    turnHandling: {
      preemptiveGeneration: { enabled: false },
    },
});

