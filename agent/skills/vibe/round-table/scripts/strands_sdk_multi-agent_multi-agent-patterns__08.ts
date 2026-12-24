import { Agent } from '@strands-agents/sdk'
import { Graph } from '@strands-agents/sdk/multiagent'

const researcher = new Agent({
  id: 'researcher',
  systemPrompt: 'You are a research specialist.',
})
const writer = new Agent({
  id: 'writer',
  systemPrompt: 'You are a writing specialist.',
})

const graph = new Graph({
  nodes: [researcher, writer],
  edges: [['researcher', 'writer']],
})

// Pass invocation state to the orchestrator
await graph.invoke('Analyze customer data', {
  invocationState: {
    userId: 'user123',
    sessionId: 'sess456',
    debugMode: true,
  },
})
