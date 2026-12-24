import { voice, llm } from '@livekit/agents';
import { z } from 'zod';

function createSetProfileFieldTool(name: string, field: string) {
  return llm.tool({
    name,
    description: `Call this function when user has provided their ${field}.`,
    parameters: z.object({
      value: z.string().describe(`The ${field} value to set`),
    }),
    execute: async ({ value }, { ctx }) => {
      // custom logic to set input
      return `field ${field} was set to ${value}`;
    },
  });
}

const assistant = voice.Agent.create({
  tools: [
    createSetProfileFieldTool('setPhoneNumber', 'phone number'),
    createSetProfileFieldTool('setEmail', 'email'),
    // ... other tools ...
  ],
  // instructions, etc ...
});

