import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *llmNode(ctx, chatCtx, toolCtx, modelSettings) {
    // Insert custom preprocessing here
    const stream = await voice.Agent.default.llmNode(
      ctx.agent,
      chatCtx,
      toolCtx,
      modelSettings,
    );
    if (!stream) return;

    for await (const chunk of stream) {
      // Insert custom postprocessing here
      yield chunk;
    }
  },
});

