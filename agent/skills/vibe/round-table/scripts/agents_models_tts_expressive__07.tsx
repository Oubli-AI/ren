import { useAgentExpression } from '@livekit/components-react';

function MoodBadge() {
  const { mood, expression } = useAgentExpression();
  return <span>{mood ?? 'neutral'}</span>;
}

