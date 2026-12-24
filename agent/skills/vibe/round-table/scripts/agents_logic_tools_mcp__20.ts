import { llm, voice } from '@livekit/agents';

const MAX_CHARS = 4000;

// Truncate large MCP tool results to avoid excessive LLM context usage.
const truncatingResolver: llm.MCPToolResultResolver = ({ result }) => {
  if (result.content.length === 0) {
    return 'Tool returned no content.';
  }
  const text = JSON.stringify(result.content.length === 1 ? result.content[0] : result.content);
  return text.length > MAX_CHARS ? `${text.slice(0, MAX_CHARS)}\n... [truncated]` : text;
};

const session = new voice.AgentSession({
  // ... other options ...
  tools: [
    new llm.MCPToolset({
      id: 'my-api',
      mcpServer: new llm.MCPServerHTTP({
        url: 'https://your-mcp-server.com/mcp',
        toolResultResolver: truncatingResolver,
      }),
    }),
  ],
});

