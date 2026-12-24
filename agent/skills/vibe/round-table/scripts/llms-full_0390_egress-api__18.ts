import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI();
const res = await api.egress.listEgress();

