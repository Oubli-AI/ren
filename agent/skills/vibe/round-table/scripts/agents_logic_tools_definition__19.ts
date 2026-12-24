const placeOrder = llm.tool({
  name: 'placeOrder',
  description: 'Place an order for an item.',
  parameters: z.object({
    item: z.string().describe('The item to order.'),
    quantity: z.number().describe('The number of items to order.'),
  }),
  execute: async ({ item, quantity }, { ctx }) => {
    // Prevent user speech from interrupting this tool mid-request
    ctx.disallowInterruptions();

    const response = await fetch('https://api.example.com/orders', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${process.env.API_KEY}`,
      },
      body: JSON.stringify({ item, quantity }),
    });
    if (!response.ok) {
      throw new llm.ToolError('Failed to place order. Please try again.');
    }
    const data = await response.json();
    return `Order ${data.orderId} placed successfully.`;
  },
});

