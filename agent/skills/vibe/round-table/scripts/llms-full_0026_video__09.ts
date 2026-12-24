export default defineAgent({
  entry: async (ctx: JobContext) => {
    await ctx.connect();

    const agent = voice.Agent.create({
      instructions: 'You are a helpful assistant.',
    });

    const session = new voice.AgentSession({
      // ... llm, stt, tts, etc.
    });

    await session.start({
      agent,
      room: ctx.room,
    });

    const avatar = new bey.AvatarSession({
      avatarId: '...', // ID of the avatar to use
    });
    await avatar.start(session, ctx.room);
  },
});

