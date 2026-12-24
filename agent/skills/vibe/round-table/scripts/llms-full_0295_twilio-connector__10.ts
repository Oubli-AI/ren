import { LiveKitAPI, RoomAgentDispatch } from 'livekit-server-sdk';
import { ConnectTwilioCallRequest_TwilioCallDirection } from '@livekit/protocol';

const api = new LiveKitAPI();

// In your webhook handler
async function handleIncomingCall(from: string, callSid: string): Promise<string> {
  const response = await api.connector.connectTwilioCall({
    twilioCallDirection: ConnectTwilioCallRequest_TwilioCallDirection.INBOUND,
    roomName: `call-${callSid}`,
    participantIdentity: from,
    participantName: from,
    agents: [new RoomAgentDispatch({ agentName: 'support-agent' })],
  });

  // Return TwiML with the WebSocket URL
  return `<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>This is LiveKit Twilio Connector.</Say>
    <Connect>
        <Stream url="${response.connectUrl}" />
    </Connect>
</Response>`;
}

