import { llm, voice } from '@livekit/agents';

const agent = voice.Agent.create({
  async onUserTurnCompleted(ctx, chatCtx, newMessage) {
    if (!newMessage.textContent || newMessage.textContent.length === 0) {
      throw new voice.StopResponse();
    }
  },
});

