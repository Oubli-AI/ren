import { llm } from '@livekit/agents';
import * as typesafe from '@livekit/agents-plugin-typesafe';

const decisionModel = new typesafe.DecisionModel({ model: 'jev-1.13.0' });

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

