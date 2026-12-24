const session = new voice.AgentSession({
  // ... stt, tts, etc.
  llm: new inference.LLM({ model: 'google/gemma-4-31b-it' }),
  toolHandling: {
    asyncOptions: {
      replyMaybeCoveredTemplate:
        'New results arrived from background tool calls (call_ids: {callIds}).\n' +
        'Deliver these results to the user now, naming the question they answer.\n' +
        'Never reply with an empty response, and never claim you already covered them.\n' +
        'Do not repeat, word for word, details you have already stated.',
    },
  },
});

