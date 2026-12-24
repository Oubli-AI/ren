function createGetContactInfoTask(chatCtx?: llm.ChatContext) {
  return voice.AgentTask.create<ContactInfoResult>({
    instructions: "Collect the user's name, email address, and phone number.",
    chatCtx,
  });
}

const customerServiceAgent = voice.Agent.create({
  instructions: 'You are a friendly customer service representative.',
  tools: [
    llm.tool({
      name: 'collectContactInfo',
      description: "Collect the user's contact information.",
      execute: async (_, { ctx }) => {
        // Pass conversation history without the agent's system prompt
        const result = await createGetContactInfoTask(
          ctx.session.currentAgent.chatCtx.copy({ excludeInstructions: true }),
        ).run();
        return `Recorded contact info for ${result.name}.`;
      },
    }),
  ],
});

