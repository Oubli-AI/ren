import { LiveKitAPI } from 'livekit-server-sdk';

async function transferParticipant(participant) {
  console.log('transfer participant initiated');

  const sipTransferOptions = {
    playDialtone: false,
  };

  const api = new LiveKitAPI();

  const transferTo = 'sip:+19495550100@us.wavix.net';

  await api.sip.transferSipParticipant(
    'open-room',
    participant.identity,
    transferTo,
    sipTransferOptions,
  );
  console.log('transfer participant');
}

