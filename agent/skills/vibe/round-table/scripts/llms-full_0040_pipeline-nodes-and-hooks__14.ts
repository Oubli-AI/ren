import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  onUserTurnCompleted(ctx, chatCtx, newMessage) {
    if (!newMessage.textContent) {
      // raise StopResponse to stop the agent from generating a reply
      throw new voice.StopResponse();
    }
  },
});

