import { Agent } from '@livekit/agents';

class MyAgent extends Agent {
  constructor() {
    super({ instructions: 'You are a helpful assistant.' });
  }

  async onEnter(): Promise<void> {
    this.session.generateReply({ instructions: 'Greet the user.' });
  }
}

