export default defineAgent({
  entry: async (ctx: JobContext) => {
    const greetParticipant = async (ctx: JobContext, p: RemoteParticipant) => {
      // Access participant identity, attributes, and metadata
      console.log(`participant joined: ${p.identity}`);

      // Filter out participants you don't need to handle
      if (p.identity === 'some-service-bot') {
        return;
      }

      // Run participant-scoped work
      await ctx.room.localParticipant?.sendText(
        `Hello, ${p.identity}!`, { topic: 'greeting' }
      );
    };

    const trackParticipantAudio = async (ctx: JobContext, p: RemoteParticipant) => {
      // Multiple entrypoints run concurrently for each participant
      console.log(`tracking audio for ${p.identity}`);
      await new Promise((resolve) => setTimeout(resolve, 60_000));
    };

    // Register entrypoints before connecting
    ctx.addParticipantEntrypoint(greetParticipant);
    ctx.addParticipantEntrypoint(trackParticipantAudio);

    await ctx.connect(undefined, AutoSubscribe.SUBSCRIBE_ALL);
  },
});

