import { useEffect } from 'react';
import { useSession, SessionProvider } from '@livekit/components-react';
import { useRNE2EEManager } from '@livekit/react-native';
import { TokenSource } from 'livekit-client';

const tokenSource = TokenSource.sandboxTokenServer('<your development token server id>');

export function App() {
  const { e2eeManager } = useRNE2EEManager({ sharedKey: 'your-shared-key' });

  const session = useSession(tokenSource, {
    agentName: 'my-agent',
    encryption: { e2eeManager: e2eeManager },
  });

  useEffect(() => {
    session.start();
    return () => {
      session.end();
    };
  }, []);

  return (
    <SessionProvider session={session}>
      {/* Your app components */}
    </SessionProvider>
  );
}

