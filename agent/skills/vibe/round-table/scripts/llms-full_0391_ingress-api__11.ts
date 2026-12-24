import { LiveKitAPI, IngressInput } from 'livekit-server-sdk';

const api = new LiveKitAPI();

const ingress = {
  name: 'my-ingress',
  roomName: 'my-room',
  participantIdentity: 'my-participant',
  participantName: 'My Participant',
  url: 'https://domain.com/video.m3u8', // or 'srt://domain.com:7001'
};

const info = await api.ingress.createIngress(IngressInput.URL_INPUT, ingress);

