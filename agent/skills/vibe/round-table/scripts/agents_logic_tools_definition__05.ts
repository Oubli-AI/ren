import { voice, llm } from '@livekit/agents';
import { z } from 'zod';

const addressAgent = voice.Agent.create({
  instructions: 'You help users provide their address.',
  tools: [
    llm.tool({
      name: 'confirmAddress',
      description: 'Confirm the address provided by the user.',
      flags: llm.ToolFlag.IGNORE_ON_ENTER,
      execute: async (_, { ctx }) => {
        // This tool is NOT available during onEnter,
        // preventing the LLM from confirming before the user speaks.
      },
    }),
  ],
  onEnter(ctx) {
    ctx.session.generateReply({
      instructions: 'Ask the user to provide their address.',
    });
  },
});

