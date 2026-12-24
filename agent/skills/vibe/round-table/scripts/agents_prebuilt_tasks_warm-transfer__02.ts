import { workflows } from '@livekit/agents';

const result = await new workflows.WarmTransferTask({
  sipCallTo: '<human-agent-phone-number>', // Human agent's phone number
  sipTrunkId: process.env.LIVEKIT_SIP_OUTBOUND_TRUNK, // Stored outbound trunk ID
  chatCtx: this.chatCtx, // Conversation history
  instructions: { extra: '<summary-instructions>' },
}).run();

