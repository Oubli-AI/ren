import { llm } from '@livekit/agents';
import * as perplexity from '@livekit/agents-plugin-perplexity';

const decisionModel = new perplexity.DecisionModel({ model: 'pplx-decider-flash-latest' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

