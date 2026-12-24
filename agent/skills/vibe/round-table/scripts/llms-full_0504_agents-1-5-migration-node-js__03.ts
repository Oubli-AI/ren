import { Agent, tool } from '@livekit/agents';

const agent = Agent.create({
  instructions: 'You are a helpful assistant.',
  tools: [
    tool({
      name: 'getWeather',
      description: 'Look up weather information for a given location.',
      execute: async ({ location }) => getWeather(location),
    }),
  ],
});

