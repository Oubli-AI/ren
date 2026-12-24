const agent = voice.Agent.create({
  onEnter(ctx) {
    ctx.session.generateReply({
      instructions: "Greet the user with a warm welcome",
    });
  },
});

