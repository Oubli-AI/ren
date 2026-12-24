import { openai } from '@livekit/agents-plugin-openai';

const llm = new openai.LLM({
  model: 'gpt-4.1-mini',
  parallelToolCalls: false,
});

