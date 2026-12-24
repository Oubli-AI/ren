import { voice } from '@livekit/agents';
import type { AudioFrame } from '@livekit/rtc-node';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *ttsNode(ctx, text, modelSettings) {
    const audioStream = await voice.Agent.default.ttsNode(
      ctx.agent,
      text,
      modelSettings,
    );
    if (!audioStream) return;

    for await (const frame of audioStream) {
      // Insert custom audio processing here
      yield frame;
    }
  },
});

