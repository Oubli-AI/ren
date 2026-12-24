import { LiveKitAPI, StreamOutput, StreamProtocol } from 'livekit-server-sdk';

const api = new LiveKitAPI();
const streamOutput = new StreamOutput({
  protocol: StreamProtocol.RTMP,
  urls: ['rtmp://live.twitch.tv/app/<stream-key>'],
});
let info = await api.egress.startRoomCompositeEgress('my-room', { stream: streamOutput });
const streamEgressId = info.egressId;

info = await api.egress.updateStream(streamEgressId, [
  'rtmp://a.rtmp.youtube.com/live2/stream-key',
]);

