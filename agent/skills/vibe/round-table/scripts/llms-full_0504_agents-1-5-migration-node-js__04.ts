import { llm, voice } from '@livekit/agents';

const agent = new voice.Agent({
  instructions: 'You are a helpful assistant.',
  tools: {
    getWeather: llm.tool({
      description: 'Look up weather information for a given location.',
      execute: async ({ location }) => getWeather(location),
    }),
  },
});

