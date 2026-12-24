import { SessionDescription } from '@livekit/protocol';

await api.connector.connectWhatsAppCall(
  callId, // from the Meta webhook
  new SessionDescription({
    type: 'answer',
    sdp: sdpFromWebhook,
  }),
);

