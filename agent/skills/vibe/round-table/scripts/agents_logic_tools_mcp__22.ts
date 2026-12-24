import { llm, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  // ... other options ...
  tools: [
    new llm.MCPToolset({
      id: 'mcp',
      mcpServer: new llm.MCPServerHTTP({
        url: 'https://your-mcp-server.com/mcp',
        // book_flight runs longer than the default per-request timeout.
        clientSessionTimeout: 120_000,
      }),
      toolOptions: {
        book_flight: {
          flags: llm.ToolFlag.CANCELLABLE,
          onDuplicate: 'confirm',
          reportProgress: true,
        },
      },
    }),
  ],
});

