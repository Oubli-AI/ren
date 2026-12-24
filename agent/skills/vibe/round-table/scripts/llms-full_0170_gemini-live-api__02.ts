import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({ model: 'google/gemini-3.8-live', voice: 'Puck' }),
});

