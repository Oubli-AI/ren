import { inference, llm, voice } from '@livekit/agents';
import { z } from 'zod';

// The subagent. A separate, more capable model with its own context, so deep
// reasoning never inflates the tokens on a conversational turn.
const reasoner = new inference.LLM({ model: 'google/gemini-3.1-pro' });

const analyze = llm.tool({
  name: 'analyze',
  description: 'Analyze a question that needs careful, multi-step reasoning.',
  // CANCELLABLE lets the LLM stop the analysis when the user moves on, so
  // abandoned reasoning stops consuming tokens. Rejecting a second analysis
  // keeps the agent from paying for the same reasoning twice.
  flags: llm.ToolFlag.CANCELLABLE,
  onDuplicate: 'reject',
  parameters: z.object({
    question: z.string().describe('The question to analyze.'),
  }),
  execute: async ({ question }, { ctx, abortSignal }) => {
    // This first update is what makes the tool non-blocking. The primary
    // agent voices an acknowledgement and the conversation continues.
    await ctx.update(`Started analyzing: ${question}`);

    // The subagent gets a focused context, not the conversation history.
    const reasonerCtx = new llm.ChatContext();
    reasonerCtx.addMessage({
      role: 'system',
      content:
        'Analyze the question thoroughly. Answer in at most three ' +
        'sentences, in plain language a voice agent can read aloud.',
    });
    reasonerCtx.addMessage({ role: 'user', content: question });

    // chat() takes no abort signal, so hold the stream and close it when the
    // tool is cancelled. Without this the filler stops but the subagent keeps
    // running, and the conversation pays for reasoning nobody hears.
    const stream = reasoner.chat({ chatCtx: reasonerCtx });
    abortSignal?.addEventListener('abort', () => stream.close(), { once: true });

    // Filler speech covers the silent intervals while the subagent runs.
    const response = await ctx.filler(
      'Still working through it.',
      { delay: 5000, interval: 10000, maxSteps: 3, signal: abortSignal },
      () => stream.collect(),
    );

    // The return value is voiced as a follow-up reply once the agent is idle.
    return response.text;
  },
});

const researchAssistant = voice.Agent.create({
  instructions:
    'You are a research assistant. Answer simple questions yourself, ' +
    'briefly and conversationally. For questions that need real analysis, ' +
    "call analyze. While it runs, say in one short sentence that you're " +
    'looking into it, then keep helping with whatever else the user asks. ' +
    'Never answer the delegated question yourself while the analysis is ' +
    'running. When the analysis arrives, always deliver it and name the ' +
    'question it answers.',
  tools: [analyze],
});

const session = new voice.AgentSession({
  // ... stt, tts, etc.
  // The primary agent. A latency-optimized model keeps every turn fast.
  llm: new inference.LLM({ model: 'google/gemma-4-31b-it' }),
});

await session.start({ agent: researchAssistant, room: ctx.room });

