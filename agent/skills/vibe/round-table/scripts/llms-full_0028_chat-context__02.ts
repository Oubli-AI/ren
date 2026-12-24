const agent = voice.Agent.create({
  onEnter(ctx) {
    console.log(ctx.agent.chatCtx.items);
  },
});

