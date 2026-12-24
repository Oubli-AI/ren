import { AccessToken, VideoGrant } from 'livekit-server-sdk';

const at = new AccessToken('api-key', 'secret-key', {
  identity: 'participant-identity',
});

const videoGrant: VideoGrant = {
  room: 'my-room',
  roomJoin: true,
  canSubscribe: true,
  canPublish: false,
  canPublishData: false,
};

at.addGrant(videoGrant);

const token = await at.toJwt();

