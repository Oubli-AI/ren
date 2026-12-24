import { inference, llm } from '@livekit/agents';
import * as azure from '@livekit/agents-plugin-azure';

const decisionModel = new llm.DecisionModelFallbackAdapter({
  models: [
    new inference.DecisionModel({ model: 'openai/gpt-6-luna-decisions' }),
    new azure.DecisionModel(),
  ],
});

