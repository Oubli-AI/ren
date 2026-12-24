import { llm, voice } from '@livekit/agents';
import { z } from 'zod';

const reservationAgent = voice.Agent.create({
  instructions:
    'You take restaurant reservations. Confirm the date, time, and ' +
    'party size with the user before booking. Always read the details ' +
    'back before calling bookReservation.',
  tools: [
    llm.tool({
      name: 'checkAvailability',
      description:
        'Check open reservation slots for a given date and meal. Call ' +
        "this when the user asks about availability. Don't call it until " +
        'you have the date, party size, and meal (must be "lunch" or "dinner"). ' +
        'Returns a speech-ready summary of available times.',
      parameters: z.object({
        date: z.string().describe('Reservation date in YYYY-MM-DD format.'),
        partySize: z.number().int().min(1).max(12)
          .describe('Number of guests, between 1 and 12.'),
        meal: z.enum(['lunch', 'dinner'])
          .describe('Either "lunch" or "dinner".'),
      }),
      execute: async ({ date, partySize, meal }) => {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 5000);
        try {
          const slots = await reservationsApi.check(date, partySize, meal, {
            signal: controller.signal,
          });
          if (slots.length === 0) {
            return `No ${meal} availability on ${date} for a party of ${partySize}.`;
          }
          return `${slots.length} ${meal} slots open on ${date}: ${slots.join(', ')}.`;
        } catch {
          throw new llm.ToolError(
            'Availability lookup is slow. Ask the user to try again in a moment.',
          );
        } finally {
          clearTimeout(timeoutId);
        }
      },
    }),

    llm.tool({
      name: 'findAlternatives',
      description:
        'Find nearby dates with availability when the requested date is full.',
      parameters: z.object({
        date: z.string().describe('Reservation date in YYYY-MM-DD format.'),
        partySize: z.number().int().min(1).max(12),
      }),
      execute: async ({ date, partySize }, { ctx }) => {
        ctx.session.say('Let me check what else is open.');
        const result = await reservationsApi.searchNearby(date, partySize);
        return result.speechSummary;
      },
    }),

    llm.tool({
      name: 'bookReservation',
      description:
        'Book a reservation. Only call after reading the details back to the user.',
      parameters: z.object({
        date: z.string().describe('Reservation date in YYYY-MM-DD format.'),
        time: z.string().describe('Reservation time in 24-hour HH:MM format.'),
        partySize: z.number().int().min(1).max(12)
          .describe('Number of guests, between 1 and 12.'),
        readBack: z.boolean().describe(
          'Set to true only after you have read the date, time, and ' +
          'party size back to the user and they have confirmed.',
        ),
      }),
      execute: async ({ date, time, partySize, readBack }, { ctx }) => {
        if (!readBack) {
          return 'Read the date, time, and party size back to the user first, then call this tool again.';
        }
        ctx.disallowInterruptions();
        const booking = await reservationsApi.book(date, time, partySize);
        return `Booked for ${partySize} on ${date} at ${time}. Confirmation #${booking.code}.`;
      },
    }),
  ],
});

const session = new voice.AgentSession({
  stt: ...,
  llm: ...,
  tts: ...,
  maxToolSteps: 5,
});

