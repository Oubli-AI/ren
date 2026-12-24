import { llm, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  // ... other options ...
  tools: [
    new llm.MCPToolset({
      id: 'api-server',
      mcpServer: new llm.MCPServerHTTP({ url: 'https://api.example.com/mcp' }),
    }),
    new llm.MCPToolset({
      id: 'filesystem',
      mcpServer: new llm.MCPServerStdio({
        command: 'npx',
        args: ['-y', '@modelcontextprotocol/server-filesystem', '/data'],
      }),
    }),
  ],
});

