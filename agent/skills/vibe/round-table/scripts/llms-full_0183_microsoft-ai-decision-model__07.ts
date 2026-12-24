import { llm } from '@livekit/agents';
import * as azure from '@livekit/agents-plugin-azure';

const decisionModel = new azure.DecisionModel();

const response = await decisionModel.evaluate({
  input: "user: I've been on hold for twenty minutes. Let me talk to a person.",
  decisions: {
    handoff: new llm.Probability('The caller asks to speak with a person.'),
    frustration: new llm.Score('How frustrated is the caller?', ['Calm', 'Annoyed', 'Angry']),
  },
});

