import * as perplexity from '@livekit/agents-plugin-perplexity';

const decisionModel = new perplexity.DecisionModel({
  model: 'pplx-decider-latest',
  mode: 'web_grounding',
});

