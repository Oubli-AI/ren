const session = new voice.AgentSession({
  // ... stt, llm, tts
  expressive: {
    speechSteering: {
      disfluencies: false,
      nonverbalSounds: { laughing: false },
      pace: 'slow',
    },
  },
});

