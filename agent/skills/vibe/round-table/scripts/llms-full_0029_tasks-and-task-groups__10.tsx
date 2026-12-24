import { llm, voice } from '@livekit/agents';
import { z } from 'zod';

interface BehavioralResults {
  strengths: string;
  weaknesses: string;
  workStyle: string;
}

function createBehavioralTask() {
  const results: Partial<BehavioralResults> = {};

  const checkCompletion = () => {
    const { strengths, weaknesses, workStyle } = results;
    if (strengths && weaknesses && workStyle) {
      task.complete({ strengths, weaknesses, workStyle });
    } else {
      task.session.generateReply({
        instructions: 'Continue collecting remaining information.',
      });
    }
  };

  const task = voice.AgentTask.create<BehavioralResults>({
    instructions: 'Collect strengths, weaknesses, and work style in any order.',
    tools: [
      llm.tool({
        name: 'recordStrengths',
        description: "Record candidate's strengths",
        parameters: z.object({
          strengthsSummary: z.string().describe("Summary of candidate's strengths"),
        }),
        execute: async ({ strengthsSummary }) => {
          results.strengths = strengthsSummary;
          checkCompletion();
        },
      }),
      llm.tool({
        name: 'recordWeaknesses',
        description: "Record candidate's weaknesses",
        parameters: z.object({
          weaknessesSummary: z.string().describe("Summary of candidate's weaknesses"),
        }),
        execute: async ({ weaknessesSummary }) => {
          results.weaknesses = weaknessesSummary;
          checkCompletion();
        },
      }),
      llm.tool({
        name: 'recordWorkStyle',
        description: "Record candidate's work style",
        parameters: z.object({
          workStyle: z.string().describe("Description of candidate's work style"),
        }),
        execute: async ({ workStyle }) => {
          results.workStyle = workStyle;
          checkCompletion();
        },
      }),
    ],
  });

  return task;
}

