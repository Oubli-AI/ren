import { voice, llm } from '@livekit/agents';

function createTechnicalSupportAgent(chatCtx: llm.ChatContext) {
  return voice.Agent.create({
    instructions: `You are a technical support specialist. Help customers troubleshoot
      product issues, setup problems, and technical questions.`,
    chatCtx,
  });
}

function createCustomerServiceAgent(chatCtx: llm.ChatContext) {
  return voice.Agent.create({
    // ... instructions, chatCtx, etc.
    chatCtx,
    tools: [
      llm.tool({
        name: 'transferToTechnicalSupport',
        description: 'Transfer the customer to technical support for product issues and troubleshooting.',
        execute: async (_, { ctx }) => {
          await ctx.session.generateReply({
            instructions: 'Inform the customer that you\'re transferring them to the technical support team.',
          });

          return llm.handoff({
            agent: createTechnicalSupportAgent(
              ctx.session.currentAgent.chatCtx.copy({ excludeInstructions: true }),
            ),
            returns: 'Transferring to technical support team',
          });
        },
      }),
    ],
  });
}

