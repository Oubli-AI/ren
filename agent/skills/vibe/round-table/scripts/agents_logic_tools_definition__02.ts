import { voice, llm } from '@livekit/agents';
import { z } from 'zod';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  tools: [
    llm.tool({
      name: 'lookupWeather',
      description: 'Look up weather information for a given location.',
      parameters: z.object({
        location: z.string().describe("The location to look up weather information for.")
      }),
      execute: async ({ location }, { ctx }) => {
        return { weather: "sunny", temperatureF: 70 };
      },
    }),
  ],
});


