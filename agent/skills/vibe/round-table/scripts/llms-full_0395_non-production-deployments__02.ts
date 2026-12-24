function resolveOpenAIKey(): string {
  // Empty string means production.
  const deployment = process.env.LIVEKIT_AGENT_DEPLOYMENT ?? '';

  if (deployment === 'staging') {
    return process.env.STAGING_OPENAI_API_KEY!;
  }
  if (deployment === 'dev') {
    return process.env.DEV_OPENAI_API_KEY!;
  }
  return process.env.OPENAI_API_KEY!;
}

const openaiKey = resolveOpenAIKey();
// ... configure your agent with openaiKey

