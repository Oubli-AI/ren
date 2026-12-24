import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI();
const info = await api.egress.stopEgress(egressId);

