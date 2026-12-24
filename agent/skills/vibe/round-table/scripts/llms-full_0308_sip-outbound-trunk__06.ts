import { LiveKitAPI } from 'livekit-server-sdk';
import { SIPTransport } from '@livekit/protocol';

const api = new LiveKitAPI();

// SIP address is the hostname or IP the SIP INVITE is sent to.
// Address format for Twilio: <trunk-name>.pstn.twilio.com
// Address format for Telnyx: sip.telnyx.com
// Address format for Plivo: <trunk-id>.zt.plivo.com
const address = 'sip.telnyx.com';

// An array of one or more provider phone numbers associated with the trunk.
const numbers = ['+12135550100'];

// Trunk options
const trunkOptions = {
  transport: SIPTransport.SIP_TRANSPORT_AUTO,
  authUsername: process.env.SIP_AUTH_USERNAME,
  authPassword: process.env.SIP_AUTH_PASSWORD,
};

const trunk = await api.sip.createSipOutboundTrunk('My trunk', address, numbers, trunkOptions);

console.log(trunk);

