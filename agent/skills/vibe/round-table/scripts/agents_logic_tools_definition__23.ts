// add a tool
await agent.updateTools([...agent.toolCtx.tools, toolA])

// remove a tool
await agent.updateTools(agent.toolCtx.tools.filter((t) => t.id !== 'toolA'))

// replace all tools
await agent.updateTools([toolA, toolB])

