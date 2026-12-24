import { createHarness } from '@strands-agents/harness'

const agent = await createHarness({
  backgroundTasks: {
    never: ['*'],
    maxConcurrency: 2,
  },
})
