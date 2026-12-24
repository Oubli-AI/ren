// Pronunciation replacements for common technical terms and abbreviations.
// Support for custom pronunciations depends on the TTS provider.
const pronunciations = {
  API: 'A P I',
  REST: 'rest',
  SQL: 'sequel',
  kubectl: 'kube control',
  AWS: 'A W S',
  UI: 'U I',
  URL: 'U R L',
  npm: 'N P M',
  LiveKit: 'Live Kit',
  async: 'a sink',
  nginx: 'engine x',
};

const agent = voice.Agent.create({
  instructions: 'You are a helpful voice AI assistant.',
  async ttsNode(ctx, text, modelSettings) {
    async function* adjustPronunciation(inputText: AsyncIterable<string>) {
      for await (const chunk of inputText) {
        let modifiedChunk = chunk;

        // Apply pronunciation rules
        for (const [term, pronunciation] of Object.entries(pronunciations)) {
          // Use word boundaries to avoid partial replacements
          const regex = new RegExp(`\\b${term}\\b`, 'gi');
          modifiedChunk = modifiedChunk.replace(regex, pronunciation);
        }

        yield modifiedChunk;
      }
    }

    // Process with modified text through base TTS implementation
    return voice.Agent.default.ttsNode(ctx.agent, adjustPronunciation(text), modelSettings);
  },
});

