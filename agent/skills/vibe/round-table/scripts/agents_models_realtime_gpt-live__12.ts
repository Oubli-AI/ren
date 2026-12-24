import { llm, voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';
import { z } from 'zod';

class Assistant extends voice.Agent {
  constructor() {
    super({
      instructions: 'You are a helpful voice assistant for an online furniture store.',
      llm: new openai.realtime.GPTLiveModel(),
      tools: [
        new openai.tools.WebSearch(), // replace with any supported provider tool
        llm.tool({
          name: 'checkOrderStatus',
          description: 'Check the delivery status of an order.',
          parameters: z.object({
            orderId: z.string().describe('The order reference, such as A1042.'),
          }),
          execute: async ({ orderId }) => {
            return `Order ${orderId} is shipped, arriving Thursday.`;
          },
        }),
      ],
    });
  }
}

