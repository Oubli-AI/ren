import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

class Assistant extends voice.Agent {
  constructor() {
    super({
      // voice persona: the top-level GPT-Live instructions
      instructions:
        'You are a helpful voice assistant for an online furniture store. ' +
        'Keep replies short and conversational. ' +
        'Ask before taking any external action. ' +
        // when to delegate, and what to say while the work is underway
        'Delegate any question about an order, a delivery, or a price, and say ' +
        "what you're checking while you wait. Answer greetings, small talk, and " +
        'questions about the store yourself.',
      llm: new openai.realtime.GPTLiveModel({
        responsesOptions: {
          instructions:
            'You handle the work the voice model delegates. Use tools when ' +
            'current information is required, and answer with a short result ' +
            'the voice model can read out.',
        },
      }),
    });
  }
}

