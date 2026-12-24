import { Agent } from '@strands-agents/sdk'
import { subagent } from '@strands-agents/sdk/vended-tools/subagent'

const agent = new Agent({
  systemPrompt: 'You are a manager.',
  tools: [subagent],
})
await agent.invoke('Research the latest TypeScript 5.x features and summarize them.')
