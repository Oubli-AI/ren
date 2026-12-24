const session = new voice.AgentSession({
  // ... stt, llm, tts, vad
  turnHandling: {
    turnDetection: new inference.TurnDetector(),
    interruption: {
      mode: 'adaptive',
    },
  },
});

