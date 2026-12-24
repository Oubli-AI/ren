import { llm } from '@livekit/agents';
import { z } from 'zod';

const bookFlight = llm.tool({
  name: 'bookFlight',
  description: 'Book a flight for the user.',
  parameters: z.object({
    origin: z.string().describe('Departure city or airport code.'),
    destination: z.string().describe('Arrival city or airport code.'),
    date: z.string().describe('Travel date (YYYY-MM-DD).'),
  }),
  execute: async ({ origin, destination, date }, { ctx, abortSignal }) => {
    await ctx.update(`Searching flights from ${origin} to ${destination} on ${date}.`);
    // agent says: "Sure, let me look up flights from New York to Tokyo on April 15th."

    const flights = await searchFlights(origin, destination, date, { signal: abortSignal });
    await ctx.update(`Found ${flights.length} options. Booking the best one now.`);
    // agent says: "I found 3 options. Booking the best one for you now."

    const booking = await confirmBooking(flights[0], { signal: abortSignal });
    return `Booked! Confirmation number: ${booking.id}`;
    // agent says: "All set. Your booking confirmation number is FL-847293."
  },
});

