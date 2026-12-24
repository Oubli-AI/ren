import { LiveKitAPI, RoomAgentDispatch } from 'livekit-server-sdk';
import { ConnectTwilioCallRequest_TwilioCallDirection } from '@livekit/protocol';

const api = new LiveKitAPI();

const res = await api.connector.connectTwilioCall({
  twilioCallDirection: ConnectTwilioCallRequest_TwilioCallDirection.OUTBOUND,
  roomName: 'twilio-connector-test',
  destinationCountry: 'US', // optional
  participantIdentity: 'test', // optional
  participantName: 'test', // optional
  agents: [new RoomAgentDispatch({ agentName: 'my-agent' })],
});

