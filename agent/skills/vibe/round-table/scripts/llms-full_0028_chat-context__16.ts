import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async onUserTurnCompleted(ctx, chatCtx, newMessage) {
    // your function that retrieves context from a database, API, or other source
    const extra = await fetchRelevantData(newMessage.textContent);
    chatCtx.addMessage({ role: 'assistant', content: extra });
    await ctx.agent.updateChatCtx(chatCtx); // persist beyond this turn
  },
});

