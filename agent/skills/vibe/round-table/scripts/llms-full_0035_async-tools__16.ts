const session = new voice.AgentSession({
  // ... stt, llm, tts, etc.
  toolHandling: {
    asyncOptions: {
      updateTemplate:
        'Background tool `{functionName}` reports: {message}. ' +
        "Acknowledge briefly. Don't summarize results that aren't in the message.",
    },
  },
});

