import { voice, llm } from '@livekit/agents';
import { z } from 'zod';

const lookupUser = llm.tool({
  name: 'lookupUser',
  description: 'Look up a user\'s information by ID.',
  parameters: z.object({
    userId: z.string(),
  }),
  execute: async ({ userId }, { ctx }) => {
    return { name: "John Doe", email: "john.doe@example.com" };
  },
});

const agentA = voice.Agent.create({
  tools: [lookupUser],
  // ...
});

const agentB = voice.Agent.create({
  tools: [lookupUser],
  // ...
});

