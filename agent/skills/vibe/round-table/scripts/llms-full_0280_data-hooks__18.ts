import { voice, metrics } from '@livekit/agents';

const turnMetrics = new Map<string, Record<string, number>>();

session.on(voice.AgentSessionEventTypes.MetricsCollected, (ev) => {
  metrics.logMetrics(ev.metrics);

  const m = ev.metrics;
  const sid = 'speechId' in m ? m.speechId : undefined;
  if (!sid) return;

  if (!turnMetrics.has(sid)) turnMetrics.set(sid, {});
  const parts = turnMetrics.get(sid)!;

  if (m.type === 'eou_metrics') {
    parts.eouDelay = m.endOfUtteranceDelayMs;
  } else if (m.type === 'llm_metrics') {
    parts.llmTtft = m.ttftMs;
  } else if (m.type === 'tts_metrics') {
    parts.ttsTtfb = m.ttfbMs;
  }
});

ctx.addShutdownCallback(async () => {
  for (const [sid, parts] of turnMetrics) {
    const total = Object.values(parts).reduce((a, b) => a + b, 0);
    console.log(`Turn ${sid}:`, parts, `total=${total.toFixed(1)}ms`);
  }
});

