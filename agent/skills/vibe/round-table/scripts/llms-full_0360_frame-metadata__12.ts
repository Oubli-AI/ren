import { Room } from 'livekit-client';

const room = new Room({
  frameMetadata: {
    worker: new Worker(new URL('livekit-client/frame-metadata-worker', import.meta.url)),
  },
});

