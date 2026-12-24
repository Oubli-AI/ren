import { voice } from '@livekit/agents';

session.on(voice.AgentSessionEventTypes.ConversationItemAdded, (ev) => {
  const m = ev.item.metrics;
  if (ev.item.role === 'assistant' && m?.e2eLatency !== undefined) {
    console.log(`E2E latency: ${m.e2eLatency.toFixed(3)}s`);
  }
});

