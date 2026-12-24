import { Agent } from '@livekit/agents';

const agent = Agent.create({
  instructions: 'You are a helpful assistant.',
  async *llmNode(ctx, chatCtx, toolCtx, modelSettings) {
    const stream = await Agent.default.llmNode(ctx.agent, chatCtx, toolCtx, modelSettings);
    if (!stream) return;

    for await (const chunk of stream) {
      // inspect or transform chunks here, then yield them downstream
      yield chunk;
    }
  },
});

