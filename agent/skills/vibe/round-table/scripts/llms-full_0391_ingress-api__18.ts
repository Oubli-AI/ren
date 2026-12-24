import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI();
await api.ingress.listIngress({ roomName: 'my-room' });

