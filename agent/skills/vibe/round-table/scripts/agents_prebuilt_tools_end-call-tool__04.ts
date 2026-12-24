import { beta, voice } from '@livekit/agents';

const supportAgent = voice.Agent.create({
  instructions: 'You are a technical support agent. Help resolve customer issues.',
  tools: [
    beta.createEndCallTool({
      extraDescription: "Only end the call after confirming the customer's issue is resolved.",
      deleteRoom: true,
      endInstructions: 'Thank the customer for their time and wish them a good day.',
    }),
  ],
});

