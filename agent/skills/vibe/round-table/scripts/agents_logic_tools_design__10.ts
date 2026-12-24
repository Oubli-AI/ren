const confirmReservation = llm.tool({
  name: 'confirmReservation',
  description:
    'Book the reservation. Only call this after reading the details back to the user.',
  parameters: z.object({
    date: z.string().describe('Reservation date in YYYY-MM-DD format.'),
    time: z.string().describe('Reservation time in 24-hour HH:MM format.'),
    partySize: z.number().int().min(1).max(12)
      .describe('Number of guests, between 1 and 12.'),
    readBack: z.boolean().describe(
      'Set to true only after you have read the date, time, and party size ' +
      'back to the user and they have confirmed.',
    ),
  }),
  execute: async ({ date, time, partySize, readBack }) => {
    if (!readBack) {
      return 'Read the date, time, and party size back to the user first, then call this tool again.';
    }
    const booking = await reservationsApi.book(date, time, partySize);
    return `Booked. Confirmation code is ${booking.confirmation}.`;
  },
});

