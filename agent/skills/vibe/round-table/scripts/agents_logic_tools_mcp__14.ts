import { llm, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  // ... other options ...
  tools: [
    new llm.MCPToolset({
      id: 'products',
      mcpServer: new llm.MCPServerHTTP({
        url: 'https://your-mcp-server.com/mcp',
        allowedTools: ['search_products', 'get_product_details'],
      }),
    }),
  ],
});

