const initialCtx = new llm.ChatContext();
initialCtx.addMessage({ role: 'assistant', content: `The user's name is ${userName}.` });

await session.start({
  room: ctx.room,
  agent: voice.Agent.create({
    instructions: 'You are a helpful assistant.',
    chatCtx: initialCtx,
  }),
});

