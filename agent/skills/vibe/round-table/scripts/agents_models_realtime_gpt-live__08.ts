import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
  llm: new openai.realtime.GPTLiveModel({
    voice: 'marin',
    // backend Responses model that handles the reasoning and the tool calls
    responsesOptions: {
      model: 'gpt-5.6-luna',
      instructions: 'Use tools when current information is required.',
    },
  }),
});

