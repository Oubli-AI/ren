import { llm, voice } from '@livekit/agents';

function createCollectConsentTask(chatCtx?: llm.ChatContext) {
  const task = voice.AgentTask.create<boolean>({
    instructions: `
      Ask for recording consent and get a clear yes or no answer.
      Be polite and professional.
    `,
    chatCtx,
    tools: [
      llm.tool({
        name: 'consentGiven',
        description: 'Use this when the user gives consent to record.',
        execute: async () => {
          task.complete(true);
        },
      }),
      llm.tool({
        name: 'consentDenied',
        description: 'Use this when the user denies consent to record.',
        execute: async () => {
          task.complete(false);
        },
      }),
    ],
    async onEnter(ctx) {
      await ctx.session.generateReply({
        instructions: `
          Briefly introduce yourself, then ask for permission to record
          the call for quality assurance and training purposes.
          Make it clear that they can decline.
        `,
      });
    },
  });

  return task;
}

