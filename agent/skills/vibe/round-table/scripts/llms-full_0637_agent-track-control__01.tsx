'use client';

import { useSession, useAgent } from '@livekit/components-react';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const { audioTrack } = useAgent();
  const handlePressedChange = (pressed: boolean) => console.log('pressed', pressed);
  const handleMediaDeviceError = (error: Error) => console.log('error', error);
  const handleActiveDeviceChange = (deviceId: string) => console.log('deviceId', deviceId);

  return (
    <AgentTrackControl
      variant="default"
      source="microphone"
      pressed={false}
      pending={false}
      disabled={false}
      // provide audioTrack to render an audio visualizer
      audioTrack={audioTrack}
      onPressedChange={handlePressedChange}
      onMediaDeviceError={handleMediaDeviceError}
      onActiveDeviceChange={handleActiveDeviceChange}
    />
  );
}
  
export function DemoWrapper() {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <Demo />
    </AgentSessionProvider>
  );
}
