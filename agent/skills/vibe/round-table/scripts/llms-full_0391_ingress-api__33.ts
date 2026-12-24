import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI();
await api.ingress.deleteIngress('ingress-id');

