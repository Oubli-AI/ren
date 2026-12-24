export default defineAgent({
  entry: async (ctx: JobContext) => {
    const session = new voice.AgentSession({
      // ... models and options
    });
    await session.start({
      // ... agent, room, and options
    });

    // do some work...

    // Graceful shutdown with draining
    session.shutdown({ drain: true });

    // Or immediate close
    await session.close();
  },
});

