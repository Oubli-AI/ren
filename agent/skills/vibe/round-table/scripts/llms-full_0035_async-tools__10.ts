const bookFlight = llm.tool({
  name: 'bookFlight',
  description: 'Book a flight for the user.',
  flags: llm.ToolFlag.CANCELLABLE,
  parameters: z.object({
    origin: z.string(),
    destination: z.string(),
    date: z.string(),
  }),
  execute: async ({ origin, destination, date }, { abortSignal }) => {
    return await bookFlightApi(origin, destination, date, { signal: abortSignal });
  },
});

