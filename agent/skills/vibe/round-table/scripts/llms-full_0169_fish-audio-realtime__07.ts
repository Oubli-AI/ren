import { AgentSession } from '@livekit/agents';
import * as fishaudio from '@livekit/agents-plugin-fishaudio';

const session = new AgentSession({
  llm: new fishaudio.realtime.RealtimeModel({ model: 'realtime-1-mini' }),
});

