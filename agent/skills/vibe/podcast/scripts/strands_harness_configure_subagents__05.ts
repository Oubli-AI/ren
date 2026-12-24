import { createHarness } from '@strands-agents/harness'

const agent = await createHarness({ builtinTools: { subagent: false } })
