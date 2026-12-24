import { AccessToken, VideoGrant } from 'livekit-server-sdk';
import { RoomAgentDispatch, RoomConfiguration } from '@livekit/protocol';

const roomName = 'name-of-room';
const participantName = 'user-name';
const agentName = 'my-agent';

const at = new AccessToken('api-key', 'secret-key', {
  identity: participantName,
});

const videoGrant: VideoGrant = { 
  room: roomName,
  roomJoin: true,
};  

at.addGrant(videoGrant);
at.roomConfig = new RoomConfiguration({
  agents: [
    new RoomAgentDispatch({
      agentName,
      metadata: "test-metadata",
      // deployment: "staging", // Optional; empty = production
    })
  ]
});

const token = await at.toJwt();
console.log('access token', token);

