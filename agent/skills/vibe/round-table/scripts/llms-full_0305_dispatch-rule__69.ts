import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI();

const rules = await api.sip.listSipDispatchRule();

console.log(rules);

