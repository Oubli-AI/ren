import { voice, waitForTrackPublication } from '@livekit/agents';
import { TrackKind } from '@livekit/rtc-node';
import { ConnectTwilioCallRequest_TwilioCallDirection, ConnectorClient } from 'livekit-server-sdk';

const session = new voice.AgentSession({
  // ... your STT, LLM, and TTS
  aecWarmupDuration: null,
});
await session.start({ agent: new MyAgent(), room: ctx.room });

const connector = new ConnectorClient(
  process.env.LIVEKIT_URL!,
  process.env.LIVEKIT_API_KEY,
  process.env.LIVEKIT_API_SECRET,
);
const { connectUrl } = await connector.connectTwilioCall({
  twilioCallDirection: ConnectTwilioCallRequest_TwilioCallDirection.OUTBOUND,
  roomName: ctx.room.name!,
  participantIdentity,
});
const streamUrl = connectUrl
  .replace(/&/g, '&amp;')
  .replace(/</g, '&lt;')
  .replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;');
const twiml = `<Response><Connect><Stream url="${streamUrl}"/></Connect></Response>`;
// Place the call through the Twilio Calls API with this TwiML.
await placeTwilioCall({ to: phoneNumber, from: twilioNumber, twiml });

try {
  await waitForTrackPublication({
    room: ctx.room,
    identity: participantIdentity,
    kind: TrackKind.KIND_AUDIO,
    signal: AbortSignal.timeout(45_000),
  });
} catch {
  ctx.shutdown('call not answered');
  return;
}

const detector = new voice.AMD(session, { participantIdentity });
let result: voice.AMDCompletedEvent;
await detector.start();
try {
  result = await detector.execute();
} finally {
  await detector.aclose();
}

