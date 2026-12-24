const bookFlight = llm.tool({
  name: 'bookFlight',
  description: 'Book a flight for the user.',
  onDuplicate: 'confirm',
  parameters: z.object({
    origin: z.string(),
    destination: z.string(),
    date: z.string(),
  }),
  execute: async ({ origin, destination, date }) => {
    return await bookFlightApi(origin, destination, date);
  },
});

