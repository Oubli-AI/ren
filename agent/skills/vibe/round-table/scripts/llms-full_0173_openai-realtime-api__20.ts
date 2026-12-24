import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.RealtimeModel({
    model: 'openai/gpt-realtime-2.1',
    turnDetection: {
      type: 'server_vad',
      threshold: 0.5,
      prefix_padding_ms: 300,
      silence_duration_ms: 500,
      create_response: true,
      interrupt_response: true,
    },
  }),
});

