import { LiveKitAPI } from 'livekit-server-sdk';

const outboundTrunkId = '<outbound-trunk-id>';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    await ctx.connect();

    const sim = ctx.simulationContext();
    const phoneNumber = resolveDialInfo(ctx).phoneNumber;

    let participant;
    if (!sim && phoneNumber) {
      // Production only: place the call and wait for the callee to pick up.
      // Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment.
      const api = new LiveKitAPI();
      await api.sip.createSipParticipant(outboundTrunkId, phoneNumber, ctx.room.name!, {
        participantIdentity: phoneNumber,
        waitUntilAnswered: true,
      });
      participant = await ctx.waitForParticipant(phoneNumber);
    } else {
      // The simulated user is already in the room, playing the callee.
      participant = await ctx.waitForParticipant();
    }

    const session = new voice.AgentSession({ /* ... configure your session ... */ });
    await session.start({
      agent,
      room: ctx.room,
      inputOptions: { participantIdentity: participant.identity },
    });
  },
});

