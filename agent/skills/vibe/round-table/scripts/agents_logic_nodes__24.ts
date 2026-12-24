import { FlushSentinel, delay, voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *llmNode(ctx, chatCtx, toolCtx, modelSettings) {
    const stream = await voice.Agent.default.llmNode(ctx.agent, chatCtx, toolCtx, modelSettings);
    if (!stream) return;

    const calledTools: string[] = [];
    let hasTextMessage = false;
    for await (const chunk of stream) {
      if (typeof chunk !== 'string' && chunk !== FlushSentinel && chunk.delta) {
        if (chunk.delta.content) hasTextMessage = true;
        if (chunk.delta.toolCalls) {
          calledTools.push(...chunk.delta.toolCalls.map((toolCall) => toolCall.name));
        }
      }
      yield chunk;
    }

    // If the model only called getWeather (with no text of its own), speak a
    // filler phrase right away instead of waiting for the tool result.
    if (!hasTextMessage && calledTools.includes('getWeather')) {
      yield 'One moment while I look that up. ';
      // Send the filler phrase to TTS immediately, ending the current
      // segment and starting a new one.
      yield FlushSentinel;

      // Simulate additional processing, then speak the rest.
      await delay(3000);
      yield 'Okay, I found what you were looking for. ';
    }
  },
});

