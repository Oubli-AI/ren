import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

class Assistant extends voice.Agent {
  constructor() {
    super({
      instructions: 'You are a helpful voice assistant.',
      llm: new openai.realtime.GPTLiveModel(),
    });
  }

  async onEnter(): Promise<void> {
    // appendThinking is a GPT-Live method, not part of DuplexSession
    const live = this.duplexSession;
    if (!(live instanceof openai.realtime.GPTLiveSession)) {
      throw new Error('Expected GPTLiveSession');
    }
    live.appendThinking('The caller is a Priority Plus member.');
  }
}

