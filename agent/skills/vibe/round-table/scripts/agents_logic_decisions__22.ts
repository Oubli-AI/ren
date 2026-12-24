const decisionModel = new inference.DecisionModel({
  model: 'openai/gpt-6-luna-decisions',
  fallback: ['google/gemini-decision-1'],
});

