import { llm } from '@livekit/agents';

const lookupReservation = llm.tool({
  name: 'lookupReservation',
  description: 'Look up a reservation by its confirmation code.',
  parameters: z.object({ confirmation: z.string() }),
  execute: async ({ confirmation }) => {
    const reservation = await reservationsApi.get(confirmation);
    if (!reservation) {
      throw new llm.ToolError(
        'No reservation matches that confirmation code. ' +
        'Ask the user to double-check the code or look in their email.',
      );
    }
    return `Reservation #${reservation.id} for ${reservation.partySize} on ${reservation.date} at ${reservation.time}.`;
  },
});

