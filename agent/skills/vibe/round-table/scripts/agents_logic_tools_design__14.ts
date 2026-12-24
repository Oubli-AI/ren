const lookupReservationStatus = llm.tool({
  name: 'lookupReservationStatus',
  description: 'Look up the status of a reservation by its confirmation code.',
  parameters: z.object({ confirmation: z.string() }),
  execute: async ({ confirmation }) => {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 5000);
    try {
      return await reservationsApi.getStatus(confirmation, { signal: controller.signal });
    } catch (err) {
      throw new llm.ToolError(
        'Reservation lookup is slow right now. Ask the user to try again in a moment.',
      );
    } finally {
      clearTimeout(timeoutId);
    }
  },
});

