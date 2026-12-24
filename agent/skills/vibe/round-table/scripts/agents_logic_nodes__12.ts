import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  onUserTurnCompleted(ctx, chatCtx, newMessage) {
    newMessage.content = ['... modified message ...'];
  },
});

