const assistant = voice.Agent.create({
  instructions: 'You are a helpful voice AI assistant.',
  async onEnter() {
    const room = getJobContext().room;

    // Send an image file to the frontend
    await room.localParticipant!.sendFile('path/to/image.png', {
      topic: 'agent-images',
    });
  },
});

