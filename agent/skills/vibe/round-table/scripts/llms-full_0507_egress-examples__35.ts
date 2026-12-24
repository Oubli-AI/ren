import { LiveKitAPI, DirectFileOutput } from 'livekit-server-sdk';

const api = new LiveKitAPI();
const output = new DirectFileOutput({
  filepath: '{room_name}/{track_id}',
  output: {
    case: 'azure',
    value: {
      accountName: 'account-name',
      accountKey: 'account-key',
      containerName: 'container-name',
    },
  },
});

const info = await api.egress.startTrackEgress('my-room', output, 'TR_TRACK_ID');

