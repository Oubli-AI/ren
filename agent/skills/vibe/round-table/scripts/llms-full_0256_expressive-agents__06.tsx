'use client';

import { useAgent, useAgentExpression } from '@livekit/components-react';
import { AgentAudioVisualizerAura } from '@/components/agents-ui/agent-audio-visualizer-aura';

export function VoiceAgentInterface() {
  const { microphoneTrack, state } = useAgent();
  const { mood } = useAgentExpression();
  const color = useMoodColor(mood, MOOD_COLORS);

  return (
    <AgentAudioVisualizerAura size="lg" state={state} color={color} audioTrack={microphoneTrack} />
  );
}

