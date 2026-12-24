import { DisconnectWhatsAppCallRequest_DisconnectReason } from '@livekit/protocol';
      
await api.connector.disconnectWhatsAppCall(
  'call-id-from-meta',
  'your-meta-access-token',
  DisconnectWhatsAppCallRequest_DisconnectReason.BUSINESS_INITIATED,
);

