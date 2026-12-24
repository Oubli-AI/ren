import { inference, llm, log, voice } from '@livekit/agents';

const decisions = {
  handoff: new llm.Probability('The caller asks to speak with a person.'),
};

class Assistant extends voice.Agent {
  private decisionModel = new inference.DecisionModel({ model: 'openai/gpt-6-luna-decisions' });

  constructor() {
    super({ instructions: 'You are a helpful voice assistant.' });
  }

  async onUserTurnCompleted(turnCtx: llm.ChatContext, newMessage: llm.ChatMessage): Promise<void> {
    const chatCtx = turnCtx.copy();
    chatCtx.insert(newMessage);

    // Don't await the evaluation, so that the reply doesn't wait for it.
    this.evaluate(chatCtx).catch((error) => log().warn({ error }, 'decision request failed'));
  }

  private async evaluate(chatCtx: llm.ChatContext): Promise<void> {
    const response = await this.decisionModel.evaluate({ input: chatCtx, decisions });
    const handoff = response.results.handoff;
    if (handoff && Number(handoff.value) > 0.8) {
      log().info('caller likely wants a human');
    }
  }
}

