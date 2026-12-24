import { voice } from '@livekit/agents';

class MyAgent extends voice.Agent {
  async onUserTurnExceeded(ev: voice.UserTurnExceededEvent): Promise<void> {
    await this.session.say('Sorry to jump in. Can I help with anything specific?');
  }
}

