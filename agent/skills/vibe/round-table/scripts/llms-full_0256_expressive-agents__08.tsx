function MoodCaption() {
  const { mood, expression } = useAgentExpression();

  return <p>{expression ?? (mood ? `feeling ${mood}` : 'neutral')}</p>;
}

