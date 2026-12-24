import { llm, toStream, voice } from '@livekit/agents';
import type { AudioFrame } from '@livekit/rtc-node';
import { z } from 'zod';

// Pre-synthesize a hold message once at startup
let holdFrames: AudioFrame[] = [];

async function preloadHoldMessage(
  tts: { synthesize(text: string): AsyncIterableIterator<{ frame: AudioFrame }> },
) {
  holdFrames = [];
  for await (const event of tts.synthesize('Let me check that for you.')) {
    holdFrames.push(event.frame);
  }
}

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  tools: [
    llm.tool({
      name: 'checkOrderStatus',
      description: 'Check the status of an order.',
      parameters: z.object({
        orderId: z.string().describe('The order ID to look up.'),
      }),
      execute: async ({ orderId }, { ctx }) => {
        // Play the hold message concurrently — don't await
        const holdHandle = ctx.session.say('Let me check that for you.', {
          // say() takes a ReadableStream, so wrap the async generator with toStream()
          audio: toStream(
            (async function* () {
              for (const frame of holdFrames) {
                yield frame;
              }
            })(),
          ),
          addToChatCtx: false,
        });

        // Call the external API (runs while the hold message plays)
        const result = await fetchOrderStatus(orderId);

        // If the API returned before the hold message finished, cancel it
        if (!holdHandle.interrupted && !holdHandle.done()) {
          holdHandle.interrupt();
        }

        return result;
      },
    }),
  ],
});

