const bookFlight = llm.tool({
  name: 'bookFlight',
  description: 'Book a flight.',
  parameters: z.object({
    origin: z.string(),
    destination: z.string(),
    date: z.string(),
  }),
  execute: async ({ origin, destination, date }, { ctx, abortSignal }) => {
    await ctx.update(
      `Searching flights from ${origin} to ${destination} on ${date}. ` +
        'This will take a couple of minutes.',
    );

    const flights = await ctx.filler(
      'Still searching, hang on a sec.',
      { delay: 5000, signal: abortSignal },
      () => searchFlights(origin, destination, date, { signal: abortSignal }),
    );

    const followups = [
      'Almost there, just confirming.',
      "Still working on it, won't be long.",
      'Hang tight, almost done.',
    ];
    const booking = await ctx.filler(
      (step) => followups[step],
      { delay: 5000, interval: 10000, maxSteps: followups.length, signal: abortSignal },
      () => confirmBooking(flights[0], { signal: abortSignal }),
    );

    return `Booked! Confirmation number: ${booking.id}`;
  },
});

