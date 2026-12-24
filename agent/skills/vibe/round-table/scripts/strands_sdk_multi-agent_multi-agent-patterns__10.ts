import { Agent } from '@strands-agents/sdk'
import { BeforeNodeCallEvent, Graph } from '@strands-agents/sdk/multiagent'

const researcher = new Agent({ id: 'researcher' })
const writer = new Agent({ id: 'writer' })

const graph = new Graph({
  nodes: [researcher, writer],
  edges: [['researcher', 'writer']],
})

graph.addHook(BeforeNodeCallEvent, (event) => {
  // Read execution progress
  console.log(`Step ${event.state.steps}, node ${event.nodeId} starting`)

  // Check a previous node's status
  const researcherState = event.state.node('researcher')
  if (researcherState) {
    console.log(`Researcher status: ${researcherState.status}`)
  }

  // Read/write custom shared state
  event.state.app.set('requestId', 'req-123')
  const requestId = event.state.app.get('requestId')
})

await graph.invoke('Write a short report on customer churn')
