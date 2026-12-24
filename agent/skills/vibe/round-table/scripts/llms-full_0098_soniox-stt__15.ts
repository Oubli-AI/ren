import { voice } from '@livekit/agents';
import * as soniox from '@livekit/agents-plugin-soniox';

const session = new voice.AgentSession({
   stt: new soniox.STT({
      model: 'stt-rt-v6',
      maxEndpointDelayMs: 2000,
      endpointSensitivity: 0.5,
      endpointLatencyAdjustmentLevel: 2,
   }),
   // ... llm, tts, etc.
});

