import { LiveKitAPI, IngressInput } from 'livekit-server-sdk';

const api = new LiveKitAPI();

const ingress = {
  name: 'my-ingress',
  roomName: 'my-room',
  participantIdentity: 'my-participant',
  participantName: 'My Participant',
  // Transcode the input stream. Can only be false for WHIP.
  enableTranscoding: false,
};

// Use IngressInput.WHIP_INPUT to create a WHIP endpoint
const info = await api.ingress.createIngress(IngressInput.RTMP_INPUT, ingress);

