// Add a tool
await agent.updateTools([...agent.toolCtx.tools, toolA]);

// Remove a tool
await agent.updateTools(agent.toolCtx.tools.filter((t) => t.id !== 'toolA'));

// Replace all tools
await agent.updateTools([toolA, toolB]);

