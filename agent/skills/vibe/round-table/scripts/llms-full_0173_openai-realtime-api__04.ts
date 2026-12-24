import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({ model: 'openai/gpt-realtime-2.1', modalities: ['text'] }),
  tts: 'fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a', // Or other TTS instance of your choice
});

