import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *realtimeAudioOutputNode(ctx, audio, modelSettings) {
    // Insert custom audio preprocessing here
    const outputStream = await voice.Agent.default.realtimeAudioOutputNode(
      ctx.agent,
      audio,
      modelSettings,
    );

    if (!outputStream) return;

    for await (const frame of outputStream) {
      // Insert custom audio postprocessing here
      yield frame;
    }
  },
});

