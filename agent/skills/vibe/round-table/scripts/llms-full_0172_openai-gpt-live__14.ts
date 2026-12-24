import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const ORDERS: Record<string, string> = {
  A1042: 'shipped, arriving Thursday',
  B2231: 'still being packed',
};

class Assistant extends voice.Agent {
  constructor() {
    super({
      instructions: 'You are a helpful voice assistant for an online furniture store.',
      llm: new openai.realtime.GPTLiveModel({ delegation: 'client' }),
    });
  }

  async onEnter(): Promise<void> {
    const live = this.duplexSession;
    if (!(live instanceof openai.realtime.GPTLiveSession)) {
      throw new Error('Expected GPTLiveSession');
    }
    live.on('delegation_created', (delegation: openai.realtime.GPTLiveDelegation) => {
      // the user's open turn is the newest part of the request
      const asked = delegation.pendingTranscript;
      console.log(`model delegated while the user said: ${asked}`);
      const orderId = Object.keys(ORDERS).find((o) => asked.toUpperCase().includes(o));
      live.appendCommentary(
        orderId ? `Order ${orderId} is ${ORDERS[orderId]}.` : 'No matching order is on file.',
        { delegationId: delegation.id },
      );
    });
  }
}

