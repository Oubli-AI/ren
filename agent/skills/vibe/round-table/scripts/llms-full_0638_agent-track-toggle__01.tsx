'use client';

import { useSession } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentTrackToggle } from '@/components/agents-ui/agent-track-toggle';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');
  
export function Demo() {
  const session = useSession(TOKEN_SOURCE);
  const handlePressedChange = (pressed: boolean) => console.log('pressed', pressed);

  return (
    <AgentSessionProvider session={session}>
      <AgentTrackToggle
        variant="default"
        source="microphone"
        pressed={false}
        pending={false}
        disabled={false}
        onPressedChange={handlePressedChange}
      />
    </AgentSessionProvider>
  );
}
