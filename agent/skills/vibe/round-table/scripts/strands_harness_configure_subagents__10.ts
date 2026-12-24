import { createHarness } from '@strands-agents/harness'

const agent = await createHarness({ builtinTools: { subagent: { maxDepth: 1 } } })
