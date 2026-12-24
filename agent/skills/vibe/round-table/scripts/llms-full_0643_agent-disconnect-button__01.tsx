'use client';

import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
import { AgentDisconnectButton } from '@/components/agents-ui/agent-disconnect-button';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export default function Demo({ session }) {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <AgentDisconnectButton
        size="default"
        variant="destructive"
        disabled={false}
      >
        End Call
      </AgentDisconnectButton>
    </AgentSessionProvider>
  );
}
