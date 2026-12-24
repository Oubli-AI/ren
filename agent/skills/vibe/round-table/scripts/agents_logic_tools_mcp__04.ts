import { llm, voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  tools: [
    new llm.MCPToolset({
      id: 'my-mcp-server',
      mcpServer: new llm.MCPServerHTTP({ url: 'https://your-mcp-server.com/mcp' }),
    }),
  ],
});

