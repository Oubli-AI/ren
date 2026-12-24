import { LiveKitAPI } from 'livekit-server-sdk';

// Reads LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET from the environment.
const api = new LiveKitAPI();

// Use the agent name you set in ServerOptions.agentName.
await api.agentDispatch.createDispatch(
  'new-room',
  'my-telephony-agent',
  { metadata: '{"phone_number": "+15105550123"}' },
);

