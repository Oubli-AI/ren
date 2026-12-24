const session = new voice.AgentSession({
  turnHandling: {
    turnDetection: new inference.TurnDetector(),
  },
  stt: new inference.STT({ language: 'es' }),
  // ... tts, llm, etc.
});

