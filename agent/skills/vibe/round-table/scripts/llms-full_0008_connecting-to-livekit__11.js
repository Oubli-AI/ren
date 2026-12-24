// Using Session API (recommended)
import { TokenSource } from 'livekit-client';
import { useSession, SessionProvider } from '@livekit/components-react';

const tokenSource = TokenSource.literal({ serverUrl: wsUrl, participantToken: token });
const session = useSession(tokenSource);

<SessionProvider session={session}>
  {/* your components here */}
</SessionProvider>

// Or using Room.connect directly (lower-level)
const room = new Room();
await room.connect(wsUrl, token);

