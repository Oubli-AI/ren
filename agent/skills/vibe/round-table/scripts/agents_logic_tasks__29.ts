const task = voice.AgentTask.create({
  onEnter(ctx) {
    ctx.session.generateReply({ instructions: 'Welcome the user.' }); // no await
  },
});

