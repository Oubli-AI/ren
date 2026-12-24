import { voice } from '@livekit/agents';

await session.start({
  agent: new MyAgent(),
  room: ctx.room,
  outputOptions: {
    jsonFormat: true,
    syncTranscription: true,
  },
});

