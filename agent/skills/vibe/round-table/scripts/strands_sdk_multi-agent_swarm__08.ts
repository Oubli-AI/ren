const swarm = new Swarm({
  nodes: [coordinator, specialist],
  maxSteps: 4,
})

for await (const event of swarm.stream('Design and implement a REST API')) {
  switch (event.type) {
    // Track handoffs between agents
    case 'multiAgentHandoffEvent':
      console.log(`\nHandoff: ${event.source} -> ${event.targets.join(', ')}`)
      break

    // Monitor individual node results
    case 'nodeResultEvent':
      console.log(`\nNode ${event.result.nodeId}: ${event.result.status}`)
      break

    // Get final result
    case 'multiAgentResultEvent':
      console.log(`\nSwarm completed: ${event.result.status}`)
      break
  }
}
