import { type JobContext, defineAgent, voice } from '@livekit/agents';
import * as cartesia from '@livekit/agents-plugin-cartesia';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const tts = new cartesia.TTS({
      model: 'sonic-3',
      voice: 'f786b574-daa5-4673-aa0c-cbe3e8534c02',
    });

    // Drain the pooled connection when the job shuts down.
    ctx.addShutdownCallback(() => tts.close());

    const session = new voice.AgentSession({
      tts,
      // ... llm, stt, etc.
    });

    // ... session.start(), etc.
  },
});

