import { type JobContext, voice, inference, Task, delay } from '@livekit/agents';

// ctx is the JobContext from the entry function
const session = new voice.AgentSession({
  stt: new inference.STT({ model: 'assemblyai/assemblyai-stt-3-7-realtime-agent' }),
  llm: new inference.LLM({ model: 'openai/gpt-6-sol' }),
  tts: new inference.TTS({ model: 'fishaudio/s3-pro', voice: 'fa4c9eb3dccc4806b382b40d61c6b10a' }),
  userAwayTimeout: 12.5, // seconds of silence before "away"
});

let task: Task<void> | null = null;

const checkIfUserPresent = async (controller: AbortController): Promise<void> => {
  // Prompt the user a few times, then end the session
  for (let i = 0; i < 3; i++) {
    if (controller.signal.aborted) return;
    const reply = await session.generateReply({
      instructions: 'The user has been inactive. Politely check if the user is still present.',
    });
    await reply.waitForPlayout();
    try {
      await delay(10000, { signal: controller.signal });
    } catch {
      return;
    }
  }
  if (!controller.signal.aborted) {
    ctx.shutdown();
  }
};

session.on(voice.AgentSessionEventTypes.UserStateChanged, (event) => {
  if (event.newState === 'away') {
    task = Task.from(checkIfUserPresent);
    return;
  }

  // User came back (speaking, listening, etc.) — cancel the check-in
  if (task) {
    task.cancel();
    task = null;
  }
});

await session.start({
  agent: voice.Agent.create({ instructions: 'You are a helpful assistant.' }),
  room: ctx.room,
});

