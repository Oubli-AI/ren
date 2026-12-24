import { voice, llm } from '@livekit/agents';
import { z } from 'zod';

function createDatabaseTool(name: string, tableName: string, operation: string) {
  return llm.tool({
    name,
    description: `Perform ${operation} operation on ${tableName} table`,
    parameters: z.object({
      recordId: z.string().describe(`ID of the record to ${operation}`),
    }),
    execute: async ({ recordId }, { ctx }) => {
      // Perform database operation
      return `Performed ${operation} on ${tableName} for record ${recordId}`;
    },
  });
}

// Create tools dynamically
const dataAgent = voice.Agent.create({
  instructions: 'You are a database assistant.',
  tools: [
    createDatabaseTool('readUsers', 'users', 'read'),
    createDatabaseTool('updateUsers', 'users', 'update'),
    createDatabaseTool('deleteUsers', 'users', 'delete'),
  ],
});

