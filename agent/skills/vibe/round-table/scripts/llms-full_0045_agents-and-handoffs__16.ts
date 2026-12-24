import { voice, llm } from '@livekit/agents';
import { z } from 'zod';

function handoffIfDone(ctx: voice.RunContext<MySessionInfo>) {
  if (ctx.userData.userName && ctx.userData.age) {
    return llm.handoff({
      agent: createCustomerServiceAgent(),
      returns: 'Information collected, transferring to customer service',
    });
  }
  return 'Please provide both your name and age.';
}

function createIntakeAgent() {
  return voice.Agent.create<MySessionInfo>({
    instructions: "You are an intake agent. Learn the user's name and age.",
    tools: [
      llm.tool({
        name: 'recordName',
        description: 'Use this tool to record the user\'s name.',
        parameters: z.object({
          name: z.string(),
        }),
        execute: async ({ name }, { ctx }) => {
          ctx.userData.userName = name;
          return handoffIfDone(ctx);
        },
      }),
      llm.tool({
        name: 'recordAge',
        description: 'Use this tool to record the user\'s age.',
        parameters: z.object({
          age: z.number(),
        }),
        execute: async ({ age }, { ctx }) => {
          ctx.userData.age = age;
          return handoffIfDone(ctx);
        },
      }),
    ],
  });
}

function createCustomerServiceAgent() {
  return voice.Agent.create<MySessionInfo>({
    instructions: 'You are a friendly customer service representative.',
    onEnter(ctx) {
      const userData = ctx.session.userData;
      ctx.session.generateReply({
      instructions: `Greet ${userData.userName} personally and offer your assistance.`,
      });
    },
  });
}

