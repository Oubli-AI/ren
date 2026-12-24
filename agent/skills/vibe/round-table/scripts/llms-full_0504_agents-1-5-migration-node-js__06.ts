// Look up a tool by name
agent.toolCtx['getWeather'];

// List tool names
Object.keys(agent.toolCtx);

// Check whether a tool exists
'getWeather' in agent.toolCtx;

// Iterate tools
Object.values(agent.toolCtx);

