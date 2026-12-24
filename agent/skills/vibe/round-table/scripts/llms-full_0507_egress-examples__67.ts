import {
  EncodingOptionsPreset,
  FileOutput,
  LiveKitAPI,
  MediaSource,
  Output,
  StartEgressRequest,
} from 'livekit-server-sdk';

const api = new LiveKitAPI();
const info = await api.egress.startEgress(
  new StartEgressRequest({
    roomName: 'my-room',
    source: { case: 'media', value: new MediaSource({ video: { case: 'videoTrackId', value: 'TR_VIDEO_TRACK_ID' } }) },
    encoding: { case: 'preset', value: EncodingOptionsPreset.PASSTHROUGH },
    outputs: [
      new Output({
        config: { case: 'file', value: new FileOutput({ filepath: 'my-track' }) },
      }),
    ],
    storage: {
      provider: {
        case: 's3',
        value: { accessKey: '', secret: '', bucket: 'my-bucket', region: '' },
      },
    },
  }),
);

