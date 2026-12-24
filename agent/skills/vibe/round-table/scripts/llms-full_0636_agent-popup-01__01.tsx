'use client';

import { TokenSource } from 'livekit-client';
import { AgentPopup_01 } from '@/components/agents-ui/blocks/agent-popup-01/components/agent-popup-block';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  return (
    <AgentPopup_01
      agentName="homepage_agent_v3"
      tokenSource={TOKEN_SOURCE}
      isPreConnectBufferEnabled={true}
      preConnectMessage="Agent is listening, ask it a question"
      audioVisualizer={{"type":"bar","barCount":3}}
      controls={{"leave":false,"microphone":true,"chat":true,"camera":true,"screenShare":true}}
    />
  );
}
