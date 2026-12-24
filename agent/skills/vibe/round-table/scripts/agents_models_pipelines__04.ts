import { inference, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  llm: new inference.RealtimeModel({ model: 'openai/gpt-realtime-2.1' }),
});

