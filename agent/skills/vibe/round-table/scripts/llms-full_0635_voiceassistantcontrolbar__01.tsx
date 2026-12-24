'use client';

import { useSession } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentSessionView_01 } from '@/components/agents-ui/blocks/agent-session-view-01/components/agent-session-block';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <AgentSessionView_01
        preConnectMessage="Agent is listening, ask it a question"
        isPreConnectBufferEnabled={true}
        controls={{"leave":true,"microphone":true,"chat":true,"camera":true,"screenShare":true}}
        audioVisualizer={{"type":"aura","colorShift":0.3}}
      />
    </AgentSessionProvider>
  );
}
