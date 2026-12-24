const agent = voice.Agent.create({
  onExit(ctx) {
    ctx.session.generateReply({
      instructions: "Tell the user a friendly goodbye before you exit.",
    });
  },
});

