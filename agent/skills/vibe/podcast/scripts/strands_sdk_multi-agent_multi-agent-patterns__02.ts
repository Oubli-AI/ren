import { Agent } from '@strands-agents/sdk'

// A specialized agent, passed directly to an orchestrator's tools
const weatherAgent = new Agent({
  name: 'weather_agent',
  description: 'Answers questions about the weather.',
  systemPrompt: 'You are a weather specialist.',
  printer: false,
})

// The orchestrator calls the specialist when the query fits
const orchestrator = new Agent({
  systemPrompt: 'Route weather questions to weather_agent; answer the rest yourself.',
  tools: [weatherAgent],
})

await orchestrator.invoke('What should I pack for Seattle this weekend?')
