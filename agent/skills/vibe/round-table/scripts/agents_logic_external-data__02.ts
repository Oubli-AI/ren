import { voice, llm, defineAgent, type JobContext } from '@livekit/agents';

function createAssistant(chatCtx: llm.ChatContext) {
  return voice.Agent.create({
    chatCtx,
    instructions: 'You are a helpful voice AI assistant.',
  });
}

export default defineAgent({
  entry: async (ctx: JobContext) => {
    // Simple lookup, but you could use a database or API here if needed
    const metadata = JSON.parse(ctx.job.metadata);
    const userName = metadata.user_name;

    const session = new voice.AgentSession({
      // ... stt, llm, tts, vad, turnDetection, etc.
    });
    
    const initialCtx = llm.ChatContext.empty();
    initialCtx.addMessage({
      role: 'assistant',
      content: `The user's name is ${userName}.`,
    });

    await session.start({
      room: ctx.room,
      agent: createAssistant(initialCtx),
      // ... inputOptions, outputOptions, etc.
    });

    await session.generateReply({
      instructions: 'Greet the user by name and offer your assistance.',
    });
  },
});

