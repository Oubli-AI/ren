import {
  LiveKitAPI,
  SipDispatchRuleDirect,
  CreateSipDispatchRuleOptions,
  ServerError,
} from 'livekit-server-sdk';

const api = new LiveKitAPI();

// Dispatch all callers to the same room
const rule: SipDispatchRuleDirect = {
  roomName: 'open-room',
  type: 'direct',
};

const options: CreateSipDispatchRuleOptions = {
  name: 'My dispatch rule',
};

try {
  const dispatchRule = await api.sip.createSipDispatchRule(rule, options);
  console.log(dispatchRule);
} catch (e) {
  if (e instanceof ServerError) {
    console.error(`${e.code} error: ${e.message}`);
  } else {
    throw e;
  }
}

