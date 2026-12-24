import { voice } from '@livekit/agents';

const customerServiceAgent = voice.Agent.create({
  instructions: 'You are a friendly customer service representative.',
  async onEnter(ctx) {
    const consent = await createCollectConsentTask(ctx.agent.chatCtx.copy()).run();

    if (consent) {
      await ctx.session.generateReply({
        instructions: 'Offer your assistance to the user.',
      });
    } else {
      await ctx.session.generateReply({
        instructions: 'Inform the user that you are unable to proceed and will end the call.',
      });
      ctx.session.shutdown({ reason: 'user-ended-call' });
    }
  },
});

