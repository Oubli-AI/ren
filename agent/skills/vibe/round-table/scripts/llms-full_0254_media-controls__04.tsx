'use client';

import { useAgent } from '@livekit/components-react';
import { AgentAudioVisualizerBar } from '@/components/agents-ui/agent-audio-visualizer-bar';

export function Demo() {
  const { microphoneTrack, state } = useAgent();

  return (
    <AgentAudioVisualizerBar
      size="lg"
      state={state}
      barCount={5}
      audioTrack={microphoneTrack}
    />
  );
}

