import { LiveKitAPI } from 'livekit-server-sdk';
import { ListUpdate } from '@livekit/protocol';

const api = new LiveKitAPI();

const ruleId = '<dispatch-rule-id>';

const updatedRuleFields = {
  name: 'My updated dispatch rule',
  trunkIds: new ListUpdate({ add: ["<trunk-id1>", "<trunk-id2>"] }), // Add trunk IDs to the dispatch rule
  metadata: "{\"is_internal\": false}",
};

const rule = await api.sip.updateSipDispatchRuleFields(
  ruleId,
  updatedRuleFields,
);

console.log(rule);

