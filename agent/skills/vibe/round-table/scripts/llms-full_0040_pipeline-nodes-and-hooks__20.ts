import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *sttNode(ctx, audio, modelSettings) {
    // Create a transformed audio stream
    async function* filteredAudio() {
      for await (const frame of audio) {
        // insert custom audio preprocessing here
        yield frame;
      }
    }

    const events = await voice.Agent.default.sttNode(
      ctx.agent,
      filteredAudio(),
      modelSettings,
    );
    if (!events) return;

    for await (const event of events) {
      // insert custom text postprocessing here
      yield event;
    }
  },
});

