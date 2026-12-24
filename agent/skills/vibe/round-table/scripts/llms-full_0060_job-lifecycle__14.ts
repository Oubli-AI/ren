import { LiveKitAPI } from 'livekit-server-sdk';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    // do some work...

    const api = new LiveKitAPI();
    await api.room.deleteRoom(ctx.job.room.name);
  },
});

