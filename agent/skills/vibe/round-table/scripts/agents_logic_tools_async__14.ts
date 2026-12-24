const bookFlight = llm.tool({
  name: 'bookFlight',
  description: 'Book a flight for the user.',
  parameters: z.object({
    origin: z.string(),
    destination: z.string(),
    date: z.string(),
  }),
  execute: async ({ origin, destination, date }, { ctx }) => {
    await ctx.update('Searching flights.');
    return await bookFlightApi(origin, destination, date);
  },
});

const session = new voice.AgentSession({
  // ... stt, llm, tts, etc.
  tools: [llm.AsyncToolset.create({ id: 'booking', tools: [bookFlight] })],
});

