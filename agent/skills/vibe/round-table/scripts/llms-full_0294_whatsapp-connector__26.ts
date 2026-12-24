import { ServerError } from 'livekit-server-sdk';
      
// In your webhook handler
async function handleWhatsAppCallWebhook(webhookData: WhatsAppCallWebhook) {
  try {
    const response = await connectorClient.acceptWhatsAppCall({
      whatsappPhoneNumberId: '<whatsapp-business-phone-number-id>',
      whatsappApiKey: '<meta-access-token>',
      whatsappCloudApiVersion: '27.0',
      whatsappCallId: webhookData.callId,
      sdp: webhookData.sdp,
      roomName: 'whatsapp-connector-room',
      agents: [{ agentName: 'whatsapp-agent' }],
      // Block until the inbound party (your agent) joins the room before returning.
      waitUntilAnswered: true,
    });
  } catch (e) {
    if (e instanceof ServerError) {
      // The agent did not join the conversation.
      console.error('Failed to accept WhatsApp call:', e.message);
    }
  }
}

