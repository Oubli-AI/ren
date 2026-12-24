import { inference, voice } from '@livekit/agents';
import * as aiCoustics from '@livekit/plugins-ai-coustics';

const session = new voice.AgentSession({
  turnHandling: {
    turnDetection: new inference.TurnDetector(),
    endpointing: {
      minDelay: 500,
      maxDelay: 3000,
    },
    interruption: {
      // To use adaptive interruption handling outside LiveKit Cloud and dev mode, uncomment the `mode` line.
      // Self-hosted usage past the monthly allowance is billed. See /deploy/admin/quotas-and-limits/#adaptive-interruption-handling for more information.
      // mode: 'adaptive',
      minDuration: 500,
      minWords: 0,
    },
    // preemptiveGeneration is enabled by default. Opt into preemptive TTS
    // for lower latency at the cost of wasted compute on cancellations.
    preemptiveGeneration: {
      preemptiveTts: false,
    },
  },
  // ... stt, tts, llm, etc.
});

await session.start({
  // ...,
  inputOptions: {
    noiseCancellation: aiCoustics.audioEnhancement({ model: aiCoustics.EnhancerModel.QuailVfL }),
  },
});

