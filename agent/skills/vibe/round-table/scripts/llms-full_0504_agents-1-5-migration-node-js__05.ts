// Look up a tool by name
agent.toolCtx.getFunctionTool('getWeather');

// List tool names
Object.keys(agent.toolCtx.functionTools);

// Check whether a tool exists
agent.toolCtx.hasTool('getWeather');

// Iterate tools
agent.toolCtx.tools; // (includes toolsets and provider tools)

