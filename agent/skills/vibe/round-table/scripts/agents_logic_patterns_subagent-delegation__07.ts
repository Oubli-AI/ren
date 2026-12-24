const checkPrice = llm.tool({
  name: 'checkPrice',
  description: 'Look up an exact price. Blocks until the answer is confirmed.',
  parameters: z.object({
    item: z.string().describe('The item to price.'),
  }),
  // No ctx.update() call, so this tool blocks the conversation.
  // confirmPrice is your own pricing lookup.
  execute: async ({ item }) => confirmPrice(item),
});

