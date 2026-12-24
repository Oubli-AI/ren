import { voice, llm } from '@livekit/agents';

function createCustomerServiceAgent() {
  return voice.Agent.create({
    instructions: `You are a friendly customer service representative. Help customers with
      general inquiries, account questions, and technical support. If a customer needs
      specialized help, transfer them to the appropriate specialist.`,
    tools: [
      llm.tool({
        name: 'transferToBilling',
        description: 'Transfer the customer to a billing specialist for account and payment questions.',
        execute: async () => {
          return llm.handoff({
            agent: createBillingAgent(),
            returns: 'Transferring to billing',
          });
        },
      }),
      llm.tool({
        name: 'transferToTechnicalSupport',
        description: 'Transfer the customer to technical support for product issues and troubleshooting.',
        execute: async () => {
          return llm.handoff({
            agent: createTechnicalSupportAgent(),
            returns: 'Transferring to technical support',
          });
        },
      }),
    ],
    onEnter(ctx) {
      ctx.session.generateReply({
        instructions: 'Greet the user warmly and offer your assistance.',
      });
    },
  });
}

function createBillingAgent() {
  return voice.Agent.create({
    instructions: `You are a billing specialist. Help customers with account questions,
      payments, refunds, and billing inquiries. Be thorough and empathetic.`,
    onEnter(ctx) {
      ctx.session.generateReply({
        instructions: 'Introduce yourself as a billing specialist and ask how you can help with their account.',
      });
    },
  });
}

function createTechnicalSupportAgent() {
  return voice.Agent.create({
    instructions: `You are a technical support specialist. Help customers troubleshoot
      product issues, setup problems, and technical questions. Ask clarifying questions
      to diagnose problems effectively.`,
    onEnter(ctx) {
      ctx.session.generateReply({
        instructions: 'Introduce yourself as a technical support specialist and offer to help with any technical issues.',
      });
    },
  });
}

