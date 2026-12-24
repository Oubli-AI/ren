import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({ model: 'xai/grok-voice-3.0', voice: 'eve' }),
});

