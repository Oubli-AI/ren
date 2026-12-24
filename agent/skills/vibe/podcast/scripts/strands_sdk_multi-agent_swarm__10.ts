const swarm = new Swarm({
  nodes: [researcher, writer],
  maxSteps: 4,
})

const result = await swarm.invoke('Design a system architecture for...')

// Check execution status
console.log('Status:', result.status)

// See which agents were involved
for (const nodeResult of result.results) {
  console.log(`Agent: ${nodeResult.nodeId}`)
}

// Get performance metrics
console.log('Duration:', result.duration, 'ms')

// Get the final output
console.log('Output:', result.content.find((b) => b.type === 'textBlock')?.text)
