import { ConnectTwilioCallRequest_TwilioCallDirection } from '@livekit/protocol';

const res = await api.connector.connectTwilioCall({
  twilioCallDirection: ConnectTwilioCallRequest_TwilioCallDirection.OUTBOUND,
  roomName: 'twilio-connector-test',
  destinationCountry: 'US',
  participantIdentity: 'test',
  participantName: 'test',
  agents: [{ agentName: 'my-agent' }],
});

// Use res.connectUrl to configure a Twilio Media Stream

