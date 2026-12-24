import { type JobContext, defineAgent, inference, tool, voice } from '@livekit/agents';
import { z } from 'zod';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    await ctx.connect();

    // In a simulation, seed deterministic state from the scenario's userdata;
    // otherwise use your real backend. The tool below reads `inventory`, so the
    // LLM sees the same tool schemas either way. Only the data changes.
    // Userdata values are typed `unknown`, so `buildFakeInventory(rooms: unknown)` validates.
    const sim = ctx.simulationContext();
    const inventory = sim
      ? buildFakeInventory(sim.userdata()['available_rooms'])
      : productionInventory();

    const agent = voice.Agent.create({
      instructions: 'You are a hotel booking assistant.',
      tools: [
        tool({
          name: 'getAvailability',
          description: 'List room types available on a date.',
          parameters: z.object({ date: z.string() }),
          execute: async ({ date }) => inventory.roomsFor(date),
        }),
      ],
    });

    const session = new voice.AgentSession({
      llm: new inference.LLM({ model: 'openai/gpt-4.1-mini' }),
      // Plus your usual stt, tts, and turn detection.
      // A text simulation drops them automatically.
    });

    await session.start({ agent, room: ctx.room });
  },
});

