import { DisconnectWhatsAppCallRequest_DisconnectReason } from '@livekit/protocol';
      
await api.connector.disconnectWhatsAppCall(
  'call-id-from-meta',
  '', // no API key needed
  DisconnectWhatsAppCallRequest_DisconnectReason.USER_INITIATED,
);

