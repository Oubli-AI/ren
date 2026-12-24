import { workflows, llm, voice } from '@livekit/agents';
import { z } from 'zod';

interface IntroResults {
  name: string;
  intro: string;
}

interface CommuteResults {
  canCommute: boolean;
  commuteMethod: string;
}

interface InterviewUserData {
  candidateName?: string;
}

function createIntroTask() {
  const task = voice.AgentTask.create<IntroResults, InterviewUserData>({
    instructions: 'Welcome the candidate and collect their name and introduction.',
    tools: [
      llm.tool({
        name: 'recordIntro',
        description: "Record the candidate's name and introduction",
        parameters: z.object({
          name: z.string().describe("The candidate's name"),
          introNotes: z.string().describe('Introduction notes'),
        }),
        execute: async ({ name, introNotes }, { ctx }) => {
          ctx.userData.candidateName = name;
          task.complete({ name, intro: introNotes });
        },
      }),
    ],
    async onEnter(ctx) {
      await ctx.session.generateReply({
        instructions: 'Welcome the candidate and gather their name.',
      });
    },
  });

  return task;
}

function createCommuteTask() {
  const task = voice.AgentTask.create<CommuteResults>({
    instructions: "Ask about the candidate's ability to commute to the office.",
    tools: [
      llm.tool({
        name: 'recordCommuteFlexibility',
        description: 'Record commute flexibility and transportation method',
        parameters: z.object({
          canCommute: z.boolean().describe('Whether the candidate can commute'),
          commuteMethod: z.string().describe('Transportation method'),
        }),
        execute: async ({ canCommute, commuteMethod }) => {
          task.complete({ canCommute, commuteMethod });
        },
      }),
    ],
  });

  return task;
}

// Set up the workflow
const taskGroup = new workflows.TaskGroup();
taskGroup.add(() => createIntroTask(), {
  id: 'intro_task',
  description: 'Collects name and introduction',
});
taskGroup.add(() => createCommuteTask(), {
  id: 'commute_task',
  description: 'Asks about commute flexibility',
});

// Execute and get results
const results = await taskGroup.run();
const taskResults = results.taskResults;

