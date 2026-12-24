import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI();
const info = await api.egress.startTrackEgress('my-room', 'wss://my-websocket-server.com', trackID);
const egressID = info.egressId;

