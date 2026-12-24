import { useAgentExpression } from '@livekit/components-react';

function MoodLabel() {
  const { mood, expression } = useAgentExpression();

  return <span title={expression ?? undefined}>{mood ?? 'neutral'}</span>;
}

