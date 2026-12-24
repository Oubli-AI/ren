import { voice } from '@livekit/agents';
import { SipClient, TwirpError } from 'livekit-server-sdk';

await session.start({ agent: new MyAgent(), room: ctx.room });

const sip = new SipClient(
  process.env.LIVEKIT_URL!,
  process.env.LIVEKIT_API_KEY,
  process.env.LIVEKIT_API_SECRET,
);
const detector = new voice.AMD(session, { participantIdentity });

let result: voice.AMDCompletedEvent;
await detector.start();
try {
  try {
    await sip.createSipParticipant(outboundTrunkId, phoneNumber, ctx.room.name!, {
      participantIdentity,
      waitUntilAnswered: true,
      timeout: 45,
    });
  } catch (error) {
    // Only a call that failed with a SIP status, such as busy, or timed out ends here.
    // Other errors, such as a wrong trunk ID, propagate.
    const callFailed =
      error instanceof TwirpError && error.metadata?.sip_status_code !== undefined;
    const timedOut = error instanceof Error && error.name === 'TimeoutError';
    if (!callFailed && !timedOut) {
      throw error;
    }
    ctx.shutdown('call not answered');
    return;
  }
  // The call may end just before waitUntilAnswered returns.
  if (!ctx.room.remoteParticipants.has(participantIdentity)) {
    ctx.shutdown('participant missing');
    return;
  }
  result = await detector.execute();
} finally {
  await detector.aclose();
}

logger.info({ category: result.category, reason: result.reason }, 'amd completed');

if (result.isError || result.reason === voice.AMDReason.PARTICIPANT_DISCONNECTED) {
  ctx.shutdown(result.reason);
} else if (result.voicemailMessagePlayed && result.category !== voice.AMDCategory.HUMAN) {
  ctx.shutdown('voicemail completed');
} else if (result.category === voice.AMDCategory.MACHINE_UNAVAILABLE) {
  ctx.shutdown('machine unavailable');
}

