const session = new voice.AgentSession({
  // ... stt, llm, tts
  expressive: {
    ttsInstructionsAppend: 'Keep laughter rare, and never sound sarcastic.',
  },
});

