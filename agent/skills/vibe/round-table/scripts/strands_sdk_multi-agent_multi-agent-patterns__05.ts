import { stdin, stdout } from 'node:process'
import { createInterface } from 'node:readline/promises'
import { Agent } from '@strands-agents/sdk'
import type { InterruptResponseContentData } from '@strands-agents/sdk'
import {
  BeforeNodeCallEvent,
  Graph,
  NodeCancelEvent,
  Status,
} from '@strands-agents/sdk/multiagent'

const researcher = new Agent({
  id: 'research',
  systemPrompt: 'You gather sources.',
  printer: false,
})
const analyst = new Agent({
  id: 'analysis',
  systemPrompt: 'You analyze the research.',
  printer: false,
})
const reviewer = new Agent({
  id: 'review',
  systemPrompt: 'You approve or reject the analysis.',
  printer: false,
})

const graph = new Graph({
  nodes: [researcher, analyst, reviewer],
  edges: [
    ['research', 'analysis'],
    ['analysis', 'review'],
  ],
  // 1. Per-node and overall deadlines; exceeding either makes invoke() throw.
  nodeTimeout: 60_000, // each node must finish within 60s
  timeout: 300_000, // the whole graph within 5 minutes
})

const gatedNode = 'review'

// 2. The cancellation reason is recorded on NodeCancelEvent.
graph.addHook(NodeCancelEvent, (event) => {
  console.log(`[cancelled] ${event.nodeId}: ${event.message}`)
})

graph.addHook(BeforeNodeCallEvent, (event) => {
  // 4. Record every handoff: the hook fires before each node runs.
  console.log(`[handoff] -> ${event.nodeId}`)

  // 3. Approval gate: pause before the one high-impact node.
  if (event.nodeId !== gatedNode) return

  const approval = event.interrupt<string>({
    name: 'myapp-approval',
    reason: { node: event.nodeId },
  })
  if (approval.trim().toLowerCase() !== 'y') {
    // 2. Cancel the node before it runs, with a recorded reason.
    event.cancel = `Human denied the ${event.nodeId} step`
  }
})

// Interrupt/resume loop: the graph pauses at the approval gate and resumes
// only after the human answers.
let result = await graph.invoke('Research, analyze, and review the Q4 incident')
while (result.status === Status.INTERRUPTED) {
  const responses: InterruptResponseContentData[] = []
  const prompt = createInterface({ input: stdin, output: stdout })
  try {
    for (const interrupt of result.interrupts ?? []) {
      if (interrupt.name !== 'myapp-approval') continue
      const { node } = interrupt.reason as { node: string }
      const answer = await prompt.question(`Approve the ${node} step? (y/N): `)
      responses.push({
        interruptResponse: { interruptId: interrupt.id, response: answer },
      })
    }
  } finally {
    prompt.close()
  }
  result = await graph.invoke(responses)
}

// COMPLETED when approved; CANCELLED when the human denied the review step.
console.log('Status:', result.status)
