import {
  EncodedFileType,
  FileOutput,
  LiveKitAPI,
  Output,
  StartEgressRequest,
  StorageConfig,
  TemplateSource,
} from 'livekit-server-sdk';

const api = new LiveKitAPI();
const info = await api.egress.startEgress(
  new StartEgressRequest({
    roomName: 'my-room',
    source: { case: 'template', value: new TemplateSource({ layout: 'grid' }) },
    outputs: [
      new Output({
        config: {
          case: 'file',
          value: new FileOutput({ fileType: EncodedFileType.MP4, filepath: 'my-room.mp4' }),
        },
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

