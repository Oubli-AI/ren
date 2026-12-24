import { stt, voice } from '@livekit/agents';
import type { AudioFrame } from '@livekit/rtc-node';
import { ReadableStream, TransformStream } from 'stream/web';

const agent = voice.Agent.create({
  async sttNode(ctx, audio, modelSettings) {
    const events = await voice.Agent.default.sttNode(ctx.agent, audio, modelSettings);
    if (!events) return null;

    return events.pipeThrough(
      new TransformStream({
        transform(event, controller) {
          if (typeof event !== 'string' && event.type === stt.SpeechEventType.FINAL_TRANSCRIPT) {
            // metadata is typed as Record<string, unknown>, so narrow before use
            const voiceProfile = event.alternatives?.[0]?.metadata?.['voice_profile'];
            if (voiceProfile && typeof voiceProfile === 'object') {
              console.log('voice profile:', voiceProfile);
            }
          }
          controller.enqueue(event);
        },
      }),
    );
  },
});

