import { voice } from '@livekit/agents';

await session.start({
  agent: voice.Agent.create({
    instructions: 'You are a helpful assistant.',
  }),
  room: ctx.room,
  outputOptions: {
    syncTranscription: false,
  },
});

