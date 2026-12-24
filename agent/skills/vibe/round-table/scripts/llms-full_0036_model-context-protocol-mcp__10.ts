import { llm, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  // ... other options ...
  tools: [
    new llm.MCPToolset({
      id: 'zapier',
      mcpServer: new llm.MCPServerHTTP({
        url: 'https://actions.zapier.com/mcp/sse',
        headers: {
          Authorization: `Bearer ${process.env.ZAPIER_API_KEY}`,
        },
      }),
    }),
  ],
});

