'use client';

import { useAgent, useSession } from '@livekit/components-react';
import { TokenSource } from 'livekit-client';
import { AgentSessionProvider } from '@/components/agents-ui/agent-session-provider';
// Swap this import for any of the five visualizers. They take the same props.
import { AgentAudioVisualizerBar } from '@/components/agents-ui/agent-audio-visualizer-bar';

const TOKEN_SOURCE = TokenSource.endpoint('/api/token');

export function Demo() {
  const { microphoneTrack, state } = useAgent();

  return (
    <AgentAudioVisualizerBar
      size="lg"
      barCount={5}
      state={state}
      audioTrack={microphoneTrack}
    />
  );
}

export default function DemoWrapper() {
  const session = useSession(TOKEN_SOURCE);

  return (
    <AgentSessionProvider session={session}>
      <Demo />
    </AgentSessionProvider>
  );
}
