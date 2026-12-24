import { llm, voice } from '@livekit/agents';
import { z } from 'zod';

const lookupUser = llm.tool({
  name: 'lookupUser',
  description: 'Look up a user by ID.',
  parameters: z.object({ userId: z.string() }),
  execute: async ({ userId }) => {
    return { name: 'Jane Doe', email: 'jane@example.com' };
  },
});

const updateUser = llm.tool({
  name: 'updateUser',
  description: "Update a user's email address.",
  parameters: z.object({ userId: z.string(), email: z.string() }),
  execute: async ({ userId }) => {
    return `Updated email for ${userId}.`;
  },
});

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  tools: [new llm.Toolset({ id: 'user-management', tools: [lookupUser, updateUser] })],
});

