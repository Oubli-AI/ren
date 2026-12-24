import { type JobContext, voice, inference } from '@livekit/agents';
import * as silero from '@livekit/agents-plugin-silero';

// ctx is the JobContext from the entry function
const session = new voice.AgentSession({
  vad: await silero.VAD.load(),
  stt: new inference.STT({ model: 'deepgram/nova-3' }),
  llm: new inference.LLM({ model: 'openai/gpt-6-sol' }),
  tts: new inference.TTS({ model: 'fishaudio/s3-pro' }),
  transcriptionTimeout: 5000, // milliseconds to wait for a transcript after speech ends
});

session.on(voice.AgentSessionEventTypes.UserTranscriptionTimeout, (ev) => {
  // Ignore short sounds that VAD picks up as speech
  if (ev.speechDuration < 700) {
    return;
  }

  session.generateReply({
    instructions: "Tell the user you didn't catch that and ask them to repeat it.",
  });
});

await session.start({
  agent: voice.Agent.create({ instructions: 'You are a helpful assistant.' }),
  room: ctx.room,
});

