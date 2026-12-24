import { AgentSession } from '@livekit/agents';
import * as fishaudio from '@livekit/agents-plugin-fishaudio';

const session = new AgentSession({
  llm: new fishaudio.realtime.RealtimeModel({
    turnDetection: {
      type: 'semantic_vad',
      eagerness: 'medium',
      create_response: true,
      interrupt_response: true,
    },
  }),
});

