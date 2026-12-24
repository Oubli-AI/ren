import { voice, llm } from '@livekit/agents';
import { LLM } from '@livekit/agents/llm';
import { z } from 'zod';

async function summarizeSession(
  summarizerLlm: llm.LLM,
  chatCtx: llm.ChatContext,
): Promise<string | null> {
  const summaryCtx = new llm.ChatContext();
  summaryCtx.addMessage({
    role: 'system',
    content: 'Summarize the conversation between user and assistant. Keep the summary brief, touching on the main topics and outcomes.',
  });

  let nSummarized = 0;
  for (const item of chatCtx.items) {
    if (item.type !== 'message') continue;
    if (item.role !== 'user' && item.role !== 'assistant') continue;
    if (item.extra?.is_summary === true) continue; // avoid summarizing previous summaries
    const text = item.textContent?.trim();
    if (text) {
      summaryCtx.addMessage({ role: 'user', content: `${item.role}: ${text}` });
      nSummarized++;
    }
  }

  if (nSummarized === 0) return null;

  const response = await summarizerLlm.chat({ chatCtx: summaryCtx }).collect();
  return response.text || null;
}

function createTriageAgent() {
  return voice.Agent.create({
    // ...
    tools: [
      llm.tool({
        name: 'transferToSpecialist',
        description: 'Hand off to a specialist once triage is complete.',
        parameters: z.object({ topic: z.string() }),
        execute: async ({ topic }, { ctx }) => {
          const sessionLlm = ctx.session.llm;
          const summary =
            sessionLlm instanceof LLM
              ? await summarizeSession(sessionLlm, ctx.session.currentAgent.chatCtx)
              : null;

          // Build a fresh context with only the summary for the next agent
          const chatCtx = new llm.ChatContext();
          if (summary) {
            chatCtx.addMessage({ role: 'system', content: `Prior conversation summary: ${summary}` });
          }

          return llm.handoff({
            agent: createSpecialistAgent(topic, chatCtx),
            returns: `Transferring to ${topic} specialist`,
          });
        },
      }),
    ],
  });
}

