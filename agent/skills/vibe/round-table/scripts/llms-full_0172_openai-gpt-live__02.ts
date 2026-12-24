import { AgentSession, inference } from '@livekit/agents';

const session = new AgentSession({
  llm: new inference.DuplexModel({
    model: 'openai/gpt-live-1',
    voice: 'marin',
    modelOptions: {
      // backend Responses model that handles the reasoning and the tool calls
      responsesOptions: {
        model: 'gpt-5.6-luna',
        instructions: 'Use tools when current information is required.',
      },
    },
  }),
});

