import { llm } from '@livekit/agents';
import { z } from 'zod';

const bookFlight = llm.tool({
  name: 'bookFlight',
  description: 'Book a flight.',
  parameters: z.object({
    origin: z.string(),
    destination: z.string(),
    date: z.string(),
  }),
  execute: async ({ origin, destination, date }, { ctx, abortSignal }) => {
    // Plays "Still searching..." once the session has been idle for 5 seconds.
    return await ctx.filler(
      'Still searching, hang on a sec.',
      { delay: 5000, signal: abortSignal },
      () => bookFlightApi(origin, destination, date, { signal: abortSignal }),
    );
  },
});

