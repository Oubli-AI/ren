import { voice, llm } from '@livekit/agents';

function createAssistant() {
  return voice.Agent.create({
    instructions: 'You are a helpful voice AI assistant.',
    tools: [
      llm.tool({
        name: 'escalateToAdvancedModel',
        description: 'Switch to a more capable model for complex requests.',
        execute: async (_, { ctx }) => {
          await ctx.session.currentAgent.updateOptions({ llm: 'openai/chat-latest' });
          return 'Switched to the advanced model.';
        },
      }),
    ],
  });
}

