// Avoid: vague description, no parameter guidance, no return contract.
const checkAvailability = llm.tool({
  name: 'checkAvailability',
  description: 'Gets data.',
  parameters: z.object({ date: z.string() }),
  execute: async ({ date }) => { /* ... */ },
});

// Prefer: specific trigger, parameter formats, return shape, exclusion rule.
const checkAvailability = llm.tool({
  name: 'checkAvailability',
  description:
    "Check open reservation slots for a given date. Call this when the user " +
    "asks about reservations. Don't call it until you have both the date " +
    "and the party size. Returns a speech-ready summary of available times.",
  parameters: z.object({
    date: z.string().describe('Reservation date in YYYY-MM-DD format.'),
    partySize: z.number().int().min(1).max(12)
      .describe('Number of guests, between 1 and 12.'),
  }),
  execute: async ({ date, partySize }) => {
    // Return a speech-ready summary.
  },
});

