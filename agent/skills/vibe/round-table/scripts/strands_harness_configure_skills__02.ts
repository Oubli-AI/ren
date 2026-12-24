import { createHarness } from '@strands-agents/harness'

const agent = await createHarness({
  skills: ['./team-skills', './project-skills'],
})
