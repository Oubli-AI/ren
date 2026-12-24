import { inference, llm, toStream, voice } from '@livekit/agents';

const FAST_LLM_PROMPT =
  "Generate a short instant response to the user's message with 5 to 10 words. " +
  'Do not answer the question directly. Examples: let me think about that, ' +
  "wait a moment, that's a good question.";

// A smaller, faster model generates the filler phrase
const fastLLM = new inference.LLM({ model: 'openai/gpt-6-luna' });

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  llm: new inference.LLM({ model: 'openai/gpt-6-sol' }),
  onUserTurnCompleted(ctx, turnCtx, newMessage) {
    // Trim the context: drop instructions and tool-call history, keep only recent items
    const fastCtx = turnCtx
      .copy({ excludeInstructions: true, excludeFunctionCall: true })
      .truncate(3);
    fastCtx.items.unshift(llm.ChatMessage.create({ role: 'system', content: FAST_LLM_PROMPT }));
    fastCtx.items.push(newMessage);

    // Stream the filler text from the fast model
    async function* fillerText() {
      for await (const chunk of fastLLM.chat({ chatCtx: fastCtx })) {
        if (chunk.delta?.content) yield chunk.delta.content;
      }
    }

    // Speak the filler without awaiting, so the main reply generates concurrently
    // say() takes a ReadableStream, so wrap the async generator with toStream()
    ctx.session.say(toStream(fillerText()), { addToChatCtx: false });
  },
});

