import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *transcriptionNode(ctx, text, modelSettings) {
    for await (const chunk of text) {
      // chunk may be a plain string or a TimedString (for TTS-aligned transcriptions)
      yield typeof chunk === 'string' ? chunk.replace('😘', '') : chunk;
    }
  },
});

