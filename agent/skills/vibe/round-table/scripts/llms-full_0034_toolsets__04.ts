import { llm, voice } from '@livekit/agents';
import { z } from 'zod';

const lookupWeather = llm.tool({
  name: 'lookupWeather',
  description: 'Look up current weather for a location.',
  parameters: z.object({ location: z.string() }),
  execute: async ({ location }) => {
    return `The weather in ${location} is sunny.`;
  },
});

const getForecast = llm.tool({
  name: 'getForecast',
  description: 'Get a multi-day weather forecast.',
  parameters: z.object({ location: z.string(), days: z.number().default(3) }),
  execute: async ({ location, days }) => {
    return `${days}-day forecast for ${location}: sunny.`;
  },
});

const weatherToolset = llm.Toolset.create({
  id: 'weather_tools',
  tools: [],
  setup: async (ctx) => {
    // initialize external connections, load config, etc.
    ctx.updateTools([lookupWeather, getForecast]);
  },
  aclose: async () => {
    // close connections, release resources
  },
});

const agent = voice.Agent.create({
  instructions: 'You are a helpful weather assistant.',
  tools: [weatherToolset],
});

