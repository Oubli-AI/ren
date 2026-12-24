import { voice } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  llm: new google.LLM({ model: 'gemini-3.5-flash' }),
  tools: [new google.GoogleSearch()],
});

