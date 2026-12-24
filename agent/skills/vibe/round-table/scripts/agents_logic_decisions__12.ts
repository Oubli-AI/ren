import {
  type JobContext,
  ServerOptions,
  beta,
  cli,
  defineAgent,
  inference,
  llm,
  voice,
} from '@livekit/agents';
import { fileURLToPath } from 'node:url';

export default defineAgent({
  entry: async (ctx: JobContext) => {
    const session = new voice.AgentSession({
      stt: new inference.STT({ model: 'assemblyai/assemblyai-stt-3-7-realtime-agent' }),
      llm: new inference.LLM({ model: 'google/gemma-4-31b-it' }),
      tts: new inference.TTS({ model: 'fishaudio/s3-pro', voice: 'fa4c9eb3dccc4806b382b40d61c6b10a' }),
    });

    const guardrail = new beta.DecisionGuardrail(session, {
      model: 'openai/gpt-6-luna-decisions',
    });

    guardrail.onUserTurn({
      decisions: {
        abusive: new llm.Probability('The caller is abusive or threatening.'),
        // 0 = Calm, 1 = Annoyed, 2 = Angry
        frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
      },
    })((ev) => {
      if (Number(ev.get('abusive', 0)) > 0.8) {
        return new beta.BlockResponse("I can't respond to that.");
      }
      if (Number(ev.get('frustration', 0)) >= 1.5) {
        return new beta.SteerResponse(
          'The caller is frustrated. Apologize first and keep the reply short.',
        );
      }
      return undefined;
    });

    await session.start({
      agent: new voice.Agent({ instructions: 'You are a helpful voice assistant.' }),
      room: ctx.room,
    });
  },
});

cli.runApp(new ServerOptions({ agent: fileURLToPath(import.meta.url) }));

