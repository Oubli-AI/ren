import { Agent } from '@livekit/agents';

const agent = Agent.create({
  instructions: 'You are a helpful assistant.',
  async ttsNode(ctx, text, modelSettings) {
    async function* replaceWords(input: AsyncIterable<string>) {
      for await (const chunk of input) {
        yield chunk.replace(/\bLiveKit\b/gi, 'Live Kit');
      }
    }
    return Agent.default.ttsNode(ctx.agent, replaceWords(text), modelSettings);
  },
});

