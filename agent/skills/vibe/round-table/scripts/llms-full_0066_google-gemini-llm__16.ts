import { voice, llm } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';
import { z } from 'zod';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  llm: new google.LLM({ model: 'gemini-3-flash-preview' }),
  tools: [
    new google.GoogleSearch(),
    llm.tool({
      name: 'getWeather',
      description: 'Look up the current weather for a location.',
      parameters: z.object({
        location: z.string().describe('The location to look up weather information for.'),
      }),
      execute: async ({ location }) => {
        return `The weather in ${location} is sunny.`;
      },
    }),
  ],
});

