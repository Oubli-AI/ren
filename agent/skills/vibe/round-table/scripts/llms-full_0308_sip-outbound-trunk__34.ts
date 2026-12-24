import { LiveKitAPI, SIPOutboundTrunkInfo } from 'livekit-server-sdk';

const api = new LiveKitAPI();

async function replaceTrunk(trunkId) {
  // Replace an outbound trunk entirely.
  const trunk = new SIPOutboundTrunkInfo({
    name: 'My replaced trunk',
    address: 'sip.telnyx.com',
    numbers: ['+17025550100'],
    metadata: '{"is_internal": true}',
    authUsername: process.env.SIP_AUTH_USERNAME,
    authPassword: process.env.SIP_AUTH_PASSWORD,
  });

  const updatedTrunk = await api.sip.updateSipOutboundTrunk(trunkId, trunk);

  return updatedTrunk;
}

replaceTrunk('<outbound-trunk-id>');

