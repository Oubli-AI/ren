import { SessionDescription } from '@livekit/protocol';

const res = await api.connector.acceptWhatsAppCall({
  whatsappPhoneNumberId: process.env.WHATSAPP_PHONE_NUMBER_ID!,
  whatsappApiKey: process.env.WHATSAPP_API_KEY!,
  whatsappCloudApiVersion: '27.0',
  whatsappCallId: callId, // from the Meta webhook
  sdp: new SessionDescription({
    type: 'offer',
    sdp: sdpFromWebhook,
  }),
  roomName: 'my-room',
  agents: [{ agentName: 'my-agent' }],
});

