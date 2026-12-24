import { LiveKitAPI } from 'livekit-server-sdk';
import {
  SIPDispatchRule,
  SIPDispatchRuleDirect,
  SIPDispatchRuleInfo,
} from '@livekit/protocol';

const api = new LiveKitAPI();

async function replaceDispatchRule(ruleId: string) {
  const ruleInfo = new SIPDispatchRuleInfo({
    name: 'My replaced dispatch rule',
    trunkIds: ['<trunk-id1>', '<trunk-id2>'],
    hidePhoneNumber: false,
    metadata: '{"is_internal": true}',
    rule: new SIPDispatchRule({
      rule: {
        case: 'dispatchRuleDirect',
        value: new SIPDispatchRuleDirect({ roomName: 'caller-room', pin: '1212' }),
      },
    }),
  });

  const updatedRule = await api.sip.updateSipDispatchRule(ruleId, ruleInfo);
  return updatedRule;
}

await replaceDispatchRule('<dispatch-rule-id>');

