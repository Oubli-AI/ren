import { inference, llm } from '@livekit/agents';
import { z } from 'zod';

const myLlm = new inference.LLM({ model: 'google/gemma-4-31b-it' });

const getWeather = llm.tool({
  name: 'getWeather',
  description: 'Get the current weather for a location.',
  parameters: z.object({
    location: z.string().describe('The city name to get weather for.'),
  }),
  execute: async ({ location }) => `The weather in ${location} is sunny and 72°F.`,
});

const toolCtx = new llm.ToolContext([getWeather]);

const chatCtx = new llm.ChatContext();
chatCtx.addMessage({ role: 'system', content: 'You are a helpful assistant.' });
chatCtx.addMessage({ role: 'user', content: "What's the weather in San Francisco?" });

// First LLM call — expect a tool call
const response = await myLlm.chat({ chatCtx, toolCtx }).collect();
console.log('text:', response.text);
console.log('toolCalls:', response.toolCalls);

// Execute each tool call and add the call and its result to the context
for (const toolCall of response.toolCalls) {
  chatCtx.insert(toolCall);
  chatCtx.insert(await llm.executeToolCall(toolCall, toolCtx));
}

// Second LLM call — expect a final text response
const final = await myLlm.chat({ chatCtx, toolCtx }).collect();
console.log('final:', final.text);

