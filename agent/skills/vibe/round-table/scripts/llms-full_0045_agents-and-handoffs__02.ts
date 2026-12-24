import { voice } from '@livekit/agents';

const helpfulAssistant = voice.Agent.create({
  instructions: 'You are a helpful voice AI assistant.',
  onEnter(ctx) {
    ctx.session.generateReply({
      instructions: 'Greet the user and ask how you can help them.',
    });
  },
});

