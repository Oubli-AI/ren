import { voice, llm } from '@livekit/agents';
import { z } from 'zod';

const stockAgent = voice.Agent.create({
  instructions: 'You are a helpful stock market assistant.',
  tools: [
    llm.tool({
      name: 'getStockPrice',
      description: 'Get the current stock price for a given ticker symbol.',
      parameters: z.object({
        symbol: z.string().describe('The stock ticker symbol, for example AAPL or GOOGL.'),
      }),
      execute: async ({ symbol }) => {
        const url = `https://livekit-stock-api.vercel.app/api/quote?symbol=${encodeURIComponent(symbol)}`;
        const response = await fetch(url);
        if (!response.ok) {
          throw new llm.ToolError(`Could not fetch stock price for ${symbol}.`);
        }
        const data = await response.json();
        return {
          symbol: data.symbol,
          price: data.price,
          volume: data.volume,
          latestTradingDay: data.latestTradingDay,
        };
      },
    }),
  ],
});

