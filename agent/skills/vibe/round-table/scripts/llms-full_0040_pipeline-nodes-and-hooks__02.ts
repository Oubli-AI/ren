import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  sttNode(ctx, audio, modelSettings) {
    // insert custom before STT processing here
    const events = voice.Agent.default.sttNode(ctx.agent, audio, modelSettings);
    // insert custom after STT processing here
    return events;
  },
});

