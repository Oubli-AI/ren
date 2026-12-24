import { SipDispatchRuleCallee } from 'livekit-server-sdk';

// Create a dispatch rule to place callers to the same phone number in the same room
const rule: SipDispatchRuleCallee = {
  roomPrefix: 'number-',
  randomize: false,
  type: 'callee',
};

