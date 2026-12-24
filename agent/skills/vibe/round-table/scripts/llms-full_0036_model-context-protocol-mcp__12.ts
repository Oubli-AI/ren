import { llm, voice } from '@livekit/agents';

const mcpServer = new llm.MCPServerHTTP({
  url: 'https://your-mcp-server.com/mcp',
  headers: { Authorization: `Bearer ${accessToken}` },
});

const session = new voice.AgentSession({
  // ... other options ...
  tools: [new llm.MCPToolset({ id: 'my-api', mcpServer })],
});

// When your token provider issues a new token, replace the headers
mcpServer.headers = { Authorization: `Bearer ${newAccessToken}` };

