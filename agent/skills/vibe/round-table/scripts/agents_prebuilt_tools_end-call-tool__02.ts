import { beta, voice } from '@livekit/agents';

const customerServiceAgent = voice.Agent.create({
  instructions: 'You are a helpful customer service agent.',
  tools: [beta.createEndCallTool()],
});

