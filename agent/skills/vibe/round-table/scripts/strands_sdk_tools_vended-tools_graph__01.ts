import { Agent } from '@strands-agents/sdk'
import { graph } from '@strands-agents/sdk/vended-tools/graph'
import { httpRequest } from '@strands-agents/sdk/vended-tools/http-request'

const agent = new Agent({ tools: [graph, httpRequest] })
await agent.invoke(
  'Research three competing vector databases in parallel, then write a comparison table.'
)
