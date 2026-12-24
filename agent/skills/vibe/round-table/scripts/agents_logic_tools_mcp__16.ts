import { llm, voice } from '@livekit/agents';

const toolset = new llm.MCPToolset({
  id: 'my-api',
  mcpServer: new llm.MCPServerHTTP({ url: 'https://your-mcp-server.com/mcp' }),
});
toolset.filterTools((tool) => tool.name.includes('search'));

const session = new voice.AgentSession({
  // ... other options ...
  tools: [toolset],
});

