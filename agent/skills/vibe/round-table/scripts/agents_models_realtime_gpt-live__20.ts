class Assistant extends voice.Agent {
  async onEnter(): Promise<void> {
    const handle = this.session.generateReply({
      instructions:
        'Greet the caller by picking up where the earlier conversation left off, ' +
        'and ask how you can help.',
    });
    try {
      await handle.waitForPlayout();
    } catch {
      console.log('the model declined to greet the caller');
    }
  }
}

