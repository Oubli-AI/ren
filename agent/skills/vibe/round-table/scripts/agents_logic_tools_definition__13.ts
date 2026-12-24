const processOrder = llm.tool({
  name: 'processOrder',
  description: 'Process an order and notify the user.',
  parameters: z.object({
    orderId: z.string(),
  }),
  execute: async ({ orderId }, { ctx }) => {
    // Notify the user and wait for speech to finish
    await ctx.session.generateReply({
      instructions: `Processing order ${orderId}. This may take a moment.`,
    });

    // Now perform the actual order processing
    const result = await processOrderInternal(orderId);
    return result;
  },
});

