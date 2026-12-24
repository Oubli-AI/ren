import {
  AudioChannel,
  AudioConfig,
  AudioRoute,
  EncodedFileType,
  FileOutput,
  LiveKitAPI,
  MediaSource,
  Output,
  ParticipantInfo_Kind,
  StartEgressRequest,
} from 'livekit-server-sdk';

const api = new LiveKitAPI();
const info = await api.egress.startEgress(
  new StartEgressRequest({
    roomName: 'my-room',
    source: {
      case: 'media',
      value: new MediaSource({
        audio: new AudioConfig({
          routes: [
            new AudioRoute({
              match: { case: 'participantKind', value: ParticipantInfo_Kind.AGENT },
              channel: AudioChannel.LEFT,
            }),
            new AudioRoute({
              match: { case: 'participantKind', value: ParticipantInfo_Kind.STANDARD },
              channel: AudioChannel.RIGHT,
            }),
          ],
        }),
      }),
    },
    outputs: [
      new Output({
        config: {
          case: 'file',
          value: new FileOutput({ fileType: EncodedFileType.OGG, filepath: 'conversation.ogg' }),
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

