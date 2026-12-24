const response = await api.connector.connectTwilioCall({
  twilioCallDirection: ConnectTwilioCallRequest_TwilioCallDirection.OUTBOUND,
  roomName: 'support-room',
  participantIdentity: 'caller-123',
  agents: [
    {
      agentName: 'customer-support-bot',
      metadata: '{"language": "en", "queue": "technical"}',
    },
  ],
});

