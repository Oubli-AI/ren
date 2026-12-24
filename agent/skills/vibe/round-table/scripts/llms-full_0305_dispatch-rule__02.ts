import {
  LiveKitAPI,
  SipDispatchRuleIndividual,
  CreateSipDispatchRuleOptions,
} from 'livekit-server-sdk';
import { RoomConfiguration, RoomAgentDispatch } from '@livekit/protocol';

const api = new LiveKitAPI();

const rule: SipDispatchRuleIndividual = {
  roomPrefix: 'call-',
  type: 'individual',
};
const options: CreateSipDispatchRuleOptions = {
  name: 'My dispatch rule',
  roomConfig: new RoomConfiguration({
    agents: [
      new RoomAgentDispatch({
        agentName: 'inbound-agent',
        metadata: 'job dispatch metadata',
      }),
    ],
  }),
};

const dispatchRule = await api.sip.createSipDispatchRule(rule, options);
console.log('created dispatch rule', dispatchRule);

