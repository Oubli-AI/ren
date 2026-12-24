import { JobContext, defineAgent, voice } from '@livekit/agents';
import type { E2EEOptions } from '@livekit/rtc-node';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const e2ee: E2EEOptions = {
      keyProviderOptions: {
        sharedKey: new TextEncoder().encode(process.env.LIVEKIT_E2EE_KEY!),
      },
    };

    // Connect with E2EE before starting the session
    await ctx.connect(e2ee);

    const session = new voice.AgentSession({ /* ... configure your session ... */ });
    await session.start({ agent: new MyAgent(), room: ctx.room });
  },
});

