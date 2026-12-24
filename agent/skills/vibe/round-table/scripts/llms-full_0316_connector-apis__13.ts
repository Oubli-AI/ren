const dialRes = await api.connector.dialWhatsAppCall({
  whatsappPhoneNumberId: process.env.WHATSAPP_PHONE_NUMBER_ID!,
  whatsappToPhoneNumber: process.env.WHATSAPP_TO_PHONE_NUMBER!,
  whatsappCloudApiVersion: '27.0',
  whatsappApiKey: process.env.WHATSAPP_API_KEY!,
  destinationCountry: 'US',
  roomName: 'whatsapp-connector-test',
  participantIdentity: 'test-identity',
  participantName: 'test-user',
  agents: [{ agentName: 'my-agent' }],
});

