import { llm, voice } from '@livekit/agents';
import { z } from 'zod';

const saveNote = llm.tool({
  name: 'save_note',
  description: 'Save a note for the user.',
  parameters: z.object({
    text: z.string().describe('The note content to save.'),
  }),
  execute: async ({ text }) => {
    // your custom logic here
    return 'Note saved successfully.';
  },
});

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant with access to a knowledge base and local tools.',
  tools: [
    new llm.MCPToolset({
      id: 'knowledge-base',
      mcpServer: new llm.MCPServerHTTP({ url: 'https://your-mcp-server.com/sse' }),
    }),
    saveNote,
  ],
});

