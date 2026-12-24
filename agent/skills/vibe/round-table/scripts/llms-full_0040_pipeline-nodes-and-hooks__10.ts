import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async onUserTurnCompleted(ctx, chatCtx, newMessage) {
    const ragContent = await myRagLookup(newMessage.textContent);
    chatCtx.addMessage({
      role: 'assistant',
      content: `Additional information relevant to the user's next message: ${ragContent}`,
    });
    await ctx.agent.updateChatCtx(chatCtx);
  },
});

