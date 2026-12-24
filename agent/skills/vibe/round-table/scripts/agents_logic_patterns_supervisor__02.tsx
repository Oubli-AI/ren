import { llm, voice } from '@livekit/agents';
import { z } from 'zod';

// Typed result returned when LookupOrderTask completes.
interface OrderLookupResult {
  orderId: string;
  status: string;
}

// Typed result returned when UpdateAddressTask completes.
interface AddressUpdateResult {
  address: string;
}

// The generic parameter ties this task to the type it returns.
function createLookupOrderTask(chatCtx?: llm.ChatContext) {
  const task = voice.AgentTask.create<OrderLookupResult>({
    instructions:
      "Ask the customer for their order number. If they don't have one, " +
      'ask them to check their email.',
    chatCtx,
    tools: [
      // Task-internal tool. The task's LLM calls this when the user
      // provides an order number. Calling task.complete(...) ends the
      // task and returns the typed result to the supervisor.
      llm.tool({
        name: 'orderNumberCollected',
        description: 'Call when the customer has provided their order number.',
        parameters: z.object({
          orderId: z.string().describe('The order number'),
        }),
        execute: async ({ orderId }) => {
          task.complete({ orderId, status: 'shipped' });
        },
      }),
    ],
    onEnter(ctx) {
      ctx.session.generateReply({
        instructions: 'Ask for the order number.',
      });
    },
  });

  return task;
}

function createUpdateAddressTask(chatCtx?: llm.ChatContext) {
  const task = voice.AgentTask.create<AddressUpdateResult>({
    instructions:
      "Collect the customer's new shipping address: street, city, state, " +
      'and zip code. Read it back to confirm before completing.',
    chatCtx,
    tools: [
      llm.tool({
        name: 'addressConfirmed',
        description: 'Call once the customer has confirmed their new address.',
        parameters: z.object({
          address: z.string().describe('The full shipping address'),
        }),
        execute: async ({ address }) => {
          task.complete({ address });
        },
      }),
    ],
    onEnter(ctx) {
      ctx.session.generateReply({
        instructions: 'Ask for the new shipping address.',
      });
    },
  });

  return task;
}

const customerServiceAgent = voice.Agent.create({
  instructions:
    'You are a customer service representative. Greet the caller and ' +
    'ask how you can help. Route their request:\n' +
    '- For questions about order status, call lookupOrder.\n' +
    '- For shipping address changes, call updateAddress.\n' +
    'After a tool returns, summarize the outcome and ask whether the ' +
    'caller needs anything else.',
  tools: [
    // Routing tool called by the supervisor's LLM to delegate to
    // the specialist task. The tool body instantiates and awaits the task,
    // then returns its result string back to the LLM, which uses it to
    // continue the conversation.
    llm.tool({
      name: 'lookupOrder',
      description: 'Use when the customer wants to check the status of an order.',
      execute: async (_, { ctx }) => {
        const result = await createLookupOrderTask(
          ctx.session.currentAgent.chatCtx.copy({ excludeInstructions: true }),
        ).run();
        return `Order ${result.orderId} is ${result.status}.`;
      },
    }),
    llm.tool({
      name: 'updateAddress',
      description: 'Use when the customer wants to change their shipping address.',
      execute: async (_, { ctx }) => {
        const result = await createUpdateAddressTask(
          ctx.session.currentAgent.chatCtx.copy({ excludeInstructions: true }),
        ).run();
        return `Updated shipping address to: ${result.address}.`;
      },
    }),
  ],
});

