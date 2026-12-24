import { llm, voice } from '@livekit/agents';
import { z } from 'zod';

let userEmail: string | null = null;

function createEmailTask(): voice.AgentTask<{ emailAddress: string }> {
  const task = voice.AgentTask.create<{ emailAddress: string }>({
    instructions:
      'Collect the user email address to confirm the booking. ' +
      'As soon as you have it, call saveEmail.',
    tools: [
      llm.tool({
        name: 'saveEmail',
        description: 'Save the user email address.',
        parameters: z.object({
          emailAddress: z.string().describe('The user email address.'),
        }),
        execute: async ({ emailAddress }) => {
          task.complete({ emailAddress });
          return `Saved email address ${emailAddress}.`;
        },
      }),
    ],
    onEnter: (ctx) => {
      ctx.session.generateReply({
        instructions: 'Ask the user for their email address in one short sentence, then call saveEmail.',
      });
    },
  });
  return task;
}

const bookFlight = llm.tool({
  name: 'bookFlight',
  description: 'Book a flight.',
  parameters: z.object({
    origin: z.string(),
    destination: z.string(),
    date: z.string(),
  }),
  execute: async ({ origin, destination, date }, { ctx }) => {
    await ctx.update(
      `Searching flights from ${origin} to ${destination} on ${date}. ` +
        'This will take a couple of minutes.',
    );
    const flights = await searchFlights(origin, destination, date);

    // Collect the email before confirming. foreground() ensures the
    // email task doesn't collide with the agent's other speech.
    if (!userEmail) {
      const email = await ctx.foreground(async () => {
        ctx.session.say('I need your email to confirm the booking.');
        return createEmailTask().run();
      });
      userEmail = email.emailAddress;
    }

    const booking = await confirmBooking(flights[0], userEmail);
    return `Booked! Confirmation number: ${booking.id}`;
  },
});

