import { llm, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  // ... other options ...
  tools: [
    new llm.MCPToolset({
      id: 'my-api',
      mcpServer: new llm.MCPServerHTTP({
        url: 'https://your-mcp-server.com/tools',
        transportType: 'streamable_http',
      }),
    }),
  ],
});

