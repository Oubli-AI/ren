import { LiveKitAPI, RoomAgentDispatch } from 'livekit-server-sdk';

const api = new LiveKitAPI();

const res = await api.connector.dialWhatsAppCall({
  whatsappPhoneNumberId: 'whatsapp-business-phone-number-id',
  whatsappToPhoneNumber: 'user-number-to-dial',
  whatsappCloudApiVersion: '27.0',
  whatsappApiKey: 'your-meta-access-token',
  destinationCountry: 'US', // optional
  roomName: 'whatsapp-connector-test', // optional
  participantIdentity: 'test-identity', // optional
  participantName: 'test-user', // optional
  agents: [new RoomAgentDispatch({ agentName: 'my-agent' })],
});

