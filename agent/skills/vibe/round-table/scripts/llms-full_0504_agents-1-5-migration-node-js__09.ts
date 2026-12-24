import { Agent } from '@livekit/agents';

const agent = Agent.create({
  instructions: 'You are a helpful assistant.',
  onEnter(ctx) {
    ctx.session.generateReply({ instructions: 'Greet the user.' });
  },
});

