import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI();
const update = {
  name: 'my-other-ingress',
  roomName: 'my-other-room',
  participantIdentity: 'my-other-participant',
  participantName: 'My Other Participant',
};

await api.ingress.updateIngress(ingressId, update);

