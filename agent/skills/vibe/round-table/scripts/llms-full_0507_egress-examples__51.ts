import {
  LiveKitAPI,
  Output,
  StartEgressRequest,
  StreamOutput,
  StreamProtocol,
  WebSource,
} from 'livekit-server-sdk';

const api = new LiveKitAPI();
const info = await api.egress.startEgress(
  new StartEgressRequest({
    source: {
      case: 'web',
      value: new WebSource({ url: 'https://my-page.com/scene', awaitStartSignal: true }),
    },
    outputs: [
      new Output({
        config: {
          case: 'stream',
          value: new StreamOutput({
            protocol: StreamProtocol.RTMP,
            urls: ['rtmps://live.example.com/live/stream-key'],
          }),
        },
      }),
    ],
  }),
);

