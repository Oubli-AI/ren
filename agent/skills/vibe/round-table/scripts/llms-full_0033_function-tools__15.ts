const getOrderStatus = llm.tool({
  name: 'getOrderStatus',
  description: 'Look up the status of an order when the user asks about it.',
  parameters: z.object({ orderId: z.string() }),
  execute: async ({ orderId }, { abortSignal }) => {
    // The abortSignal is aborted if the user interrupts. Forwarding it to
    // fetch cancels the request instead of letting it run to completion.
    const response = await fetch(
      `https://api.example.com/orders/${encodeURIComponent(orderId)}`,
      { signal: abortSignal },
    );
    return await response.json();
  },
});

