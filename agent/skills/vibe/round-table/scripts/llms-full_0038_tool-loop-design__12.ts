const findAlternativeTimes = llm.tool({
  name: 'findAlternativeTimes',
  description:
    "Find available reservation times on a given date when the user's first choice is full.",
  parameters: z.object({
    date: z.string().describe('Reservation date in YYYY-MM-DD format.'),
    partySize: z.number().int().min(1).max(12),
  }),
  execute: async ({ date, partySize }, { ctx }) => {
    ctx.session.say('Let me see what else is open.');
    const result = await reservationsApi.searchTimes(date, partySize);
    return result.speechSummary;
  },
});

