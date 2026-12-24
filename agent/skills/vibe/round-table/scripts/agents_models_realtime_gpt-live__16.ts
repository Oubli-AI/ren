import { llm, voice } from '@livekit/agents';

function priorConversation(): llm.ChatContext {
  const chatCtx = llm.ChatContext.empty();
  chatCtx.addMessage({ role: 'user', content: 'Hi, I ordered a standing desk last week.' });
  chatCtx.addMessage({
    role: 'assistant',
    content: 'Thanks for calling. I have your order A1042 on file.',
  });
  return chatCtx;
}

class Assistant extends voice.Agent {
  constructor() {
    super({
      instructions: 'You are a helpful voice assistant for an online furniture store.',
      chatCtx: priorConversation(),
    });
  }
}

