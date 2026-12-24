import { tool } from '@strands-agents/sdk'
import { z } from 'zod'

const queryDataTool = tool({
  name: 'query_data',
  description: 'Query data with user context',
  inputSchema: z.object({
    query: z.string(),
  }),
  callback: (input, context) => {
    const userId = context?.invocationState.userId
    const debugMode = context?.invocationState.debugMode
    // Use context for personalized queries...
    return `Results for ${userId}`
  },
})
