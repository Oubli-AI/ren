import { inference, llm } from '@livekit/agents';

const decisionModel = new inference.DecisionModel({ model: 'google/gemini-decision-2' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
  },
});

