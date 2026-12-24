import { inference, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  llm: new inference.DuplexModel({ model: 'openai/gpt-live-1', voice: 'marin' }),
});

