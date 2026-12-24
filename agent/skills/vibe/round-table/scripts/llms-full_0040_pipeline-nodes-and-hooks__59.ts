import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  async onUserTurnExceeded(ctx, ev) {
    await ctx.session.say('Sorry to jump in. Can I help with anything specific?');
  },
});

