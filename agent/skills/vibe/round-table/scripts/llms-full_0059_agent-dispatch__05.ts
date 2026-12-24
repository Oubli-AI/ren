import { LiveKitAPI } from 'livekit-server-sdk';

const roomName = 'my-room';
const agentName = 'test-agent';

async function createExplicitDispatch() {
  const api = new LiveKitAPI();

  // create a dispatch request for an agent named "test-agent" to join "my-room"
  const dispatch = await api.agentDispatch.createDispatch(roomName, agentName, {
    metadata: '{"user_id": "12345"}',
    // deployment: 'staging', // Optional; empty = production
  });
  console.log('created dispatch', dispatch);

  const dispatches = await api.agentDispatch.listDispatch(roomName);
  console.log(`there are ${dispatches.length} dispatches in ${roomName}`);
}

