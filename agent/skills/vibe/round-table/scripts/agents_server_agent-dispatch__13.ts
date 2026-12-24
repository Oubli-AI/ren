import { type JobContext, defineAgent } from '@livekit/agents';
import { ParticipantInfo_Kind } from '@livekit/protocol';
import { RoomServiceClient, ServerError } from 'livekit-server-sdk';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const roomService = new RoomServiceClient(
      process.env.LIVEKIT_URL!,
      process.env.LIVEKIT_API_KEY!,
      process.env.LIVEKIT_API_SECRET!,
    );

    let callerPresent: boolean;
    try {
      const participants = await roomService.listParticipants(ctx.job.room!.name);
      callerPresent = participants.some((p) => p.kind === ParticipantInfo_Kind.SIP);
    } catch (e) {
      if (!(e instanceof ServerError) || e.code !== 'not_found') {
        throw e;
      }
      // The room no longer exists.
      callerPresent = false;
    }

    if (!callerPresent) {
      ctx.shutdown('caller left before the agent joined');
      return;
    }

    await ctx.connect();
    // Start your AgentSession here...
  },
});

